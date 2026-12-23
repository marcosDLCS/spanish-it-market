"""SEPE Datos del Paro CSV/XLSX parser and official HTTPS downloader."""

from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

import openpyxl

from src.domain.exceptions import IngestionError
from src.domain.models import MarketIndicator, SourceMetadata, TimeSeriesPoint
from src.domain.sources import (
    SEPE_IT_CNAE09_DIVISIONS,
    SEPE_IT_CNO11_PREFIXES,
    SPAIN_GEO_CODE,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
)
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager

SEPE_OPEN_DATA_PORTAL: Final[str] = (
    "https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html"
)
SEPE_BASE_URL: Final[str] = (
    "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos"
)
_SUPPORTED_ENCODINGS: Final[tuple[str, ...]] = ("utf-8-sig", "utf-8", "latin-1", "cp1252")
_SUPPORTED_DELIMITERS: Final[tuple[str, ...]] = (";", ",", "\t")

_SPANISH_MONTHS: Final[dict[str, int]] = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_PERIOD_YM_RE = re.compile(r"(\d{4})[-/_]?(\d{2})")
_CODE_DIGITS_RE = re.compile(r"(\d{2,4})")


def _normalize_header(value: str) -> str:
    return (
        value.strip()
        .lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ñ", "n")
    )


def _find_column(headers: dict[str, int], candidates: Sequence[str]) -> int | None:
    for name in candidates:
        for header, idx in headers.items():
            if name in header:
                return idx
    return None


def _parse_year_month(raw: str) -> tuple[int, int] | None:
    """Parse SEPE period strings like '202501', '2025-01', or 'Enero de 2025'."""
    text = raw.strip().lower()
    if not text:
        return None
    for month_name, month_num in _SPANISH_MONTHS.items():
        if month_name in text:
            year_match = re.search(r"(20\d{2})", text)
            if year_match:
                return int(year_match.group(1)), month_num
    match = _PERIOD_YM_RE.search(text)
    if match:
        year = int(match.group(1))
        month = int(match.group(2))
        if 2000 <= year <= 2100 and 1 <= month <= 12:
            return year, month
    return None


def _parse_numeric(raw: object) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip()
    if not text or text in ("-", ".."):
        return None
    # Handle Spanish thousands separators (e.g. "1.234") and decimal commas ("12,5").
    if "." in text and "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    elif re.match(r"^\d{1,3}(\.\d{3})+$", text):
        text = text.replace(".", "")
    try:
        return float(text)
    except ValueError:
        return None


def _extract_leading_code(raw: str) -> str:
    match = _CODE_DIGITS_RE.match(raw.strip())
    return match.group(1) if match else ""


def _read_tabular_rows(raw_bytes: bytes, filename: str) -> list[list[str]]:
    """Read CSV (auto-detecting encoding/delimiter) or XLSX rows as stripped strings."""
    suffix = Path(filename).suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        workbook = openpyxl.load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
        try:
            sheet = workbook.active
            if sheet is None:
                return []
            return [
                ["" if cell is None else str(cell).strip() for cell in row]
                for row in sheet.iter_rows(values_only=True)
            ]
        finally:
            workbook.close()

    decoded_text: str | None = None
    for encoding in _SUPPORTED_ENCODINGS:
        try:
            decoded_text = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if decoded_text is None:
        raise IngestionError(
            f"Could not decode SEPE CSV file '{filename}' with supported encodings."
        )

    sample = "\n".join(decoded_text.splitlines()[:20])
    delimiter = max(_SUPPORTED_DELIMITERS, key=lambda d: sample.count(d))
    reader = csv.reader(io.StringIO(decoded_text), delimiter=delimiter)
    return [[cell.strip() for cell in row] for row in reader]


def _locate_header_index(rows: list[list[str]]) -> int:
    """Skip SEPE banner/title rows to locate the first tabular header row."""
    keywords = ("mes", "periodo", "fecha", "cno", "cnae", "ocupacion", "actividad", "paro", "total")
    for idx, row in enumerate(rows[:25]):
        joined = " ".join(_normalize_header(cell) for cell in row if cell)
        hits = sum(1 for kw in keywords if kw in joined)
        if hits >= 2 and len([c for c in row if c]) >= 3:
            return idx
    raise IngestionError("Could not locate a valid header row in SEPE dataset.")


def _build_monthly_indicators(
    raw_bytes: bytes,
    filename: str,
    metadata: SourceMetadata,
    *,
    window_years: int,
) -> list[MarketIndicator]:
    """Filter SEPE rows by CNO-11 (ICT specialists) or CNAE-09 (IT sector) and aggregate."""
    rows = _read_tabular_rows(raw_bytes, filename)
    if not rows:
        return []
    header_idx = _locate_header_index(rows)
    header_map = {
        _normalize_header(col): idx for idx, col in enumerate(rows[header_idx]) if col.strip()
    }

    period_col = _find_column(header_map, ("codigo mes", "mes", "periodo", "fecha"))
    cno_col = _find_column(header_map, ("cno", "ocupacion"))
    cnae_col = _find_column(header_map, ("cnae", "actividad", "seccion"))
    unemp_col = _find_column(header_map, ("total paro", "paro registrado", "paro"))
    contract_col = _find_column(header_map, ("total contrato", "contratos"))

    is_cno_scope = metadata.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
    code_col = cno_col if is_cno_scope else cnae_col
    if period_col is None or code_col is None:
        return []

    unemp_totals: dict[tuple[int, int], float] = defaultdict(float)
    contract_totals: dict[tuple[int, int], float] = defaultdict(float)
    max_year = 0

    for data_row in rows[header_idx + 1 :]:
        if len(data_row) <= max(period_col, code_col):
            continue
        code = _extract_leading_code(data_row[code_col])
        if is_cno_scope:
            if not any(code.startswith(prefix) for prefix in SEPE_IT_CNO11_PREFIXES):
                continue
        else:
            if not any(code.startswith(div) for div in SEPE_IT_CNAE09_DIVISIONS):
                continue

        ym = _parse_year_month(data_row[period_col])
        if ym is None:
            continue
        year, month = ym
        if year > max_year:
            max_year = year

        if unemp_col is not None and unemp_col < len(data_row):
            val = _parse_numeric(data_row[unemp_col])
            if val is not None:
                unemp_totals[(year, month)] += val
        if contract_col is not None and contract_col < len(data_row):
            val = _parse_numeric(data_row[contract_col])
            if val is not None:
                contract_totals[(year, month)] += val

    if max_year == 0:
        return []
    min_year = max_year - max(window_years, 1) + 1

    indicators: list[MarketIndicator] = []
    for metric_key, label, totals in (
        (
            "paro_registrado",
            f"SEPE registered unemployment ({metadata.taxonomy.value})",
            unemp_totals,
        ),
        (
            "contratos_registrados",
            f"SEPE registered contracts ({metadata.taxonomy.value})",
            contract_totals,
        ),
    ):
        scoped = {ym: val for ym, val in totals.items() if ym[0] >= min_year}
        if not scoped:
            continue
        months_per_year: dict[int, set[int]] = defaultdict(set)
        for year, month in scoped:
            months_per_year[year].add(month)

        points = tuple(
            TimeSeriesPoint(
                period=f"{year:04d}-{month:02d}",
                year=year,
                subperiod=month,
                frequency=PeriodFrequency.MONTHLY,
                geo=SPAIN_GEO_CODE,
                value=scoped[(year, month)],
                unit="PERSONS" if metric_key == "paro_registrado" else "CONTRACTS",
                status=(
                    PeriodStatus.INCOMPLETE
                    if len(months_per_year[year]) < 12
                    else PeriodStatus.FINAL
                ),
                taxonomy=metadata.taxonomy,
            )
            for year, month in sorted(scoped)
        )
        indicators.append(
            MarketIndicator(
                indicator_id=f"sepe_{metadata.dataset_id}_{metric_key}",
                label=label,
                taxonomy=metadata.taxonomy,
                frequency=PeriodFrequency.MONTHLY,
                unit="PERSONS" if metric_key == "paro_registrado" else "CONTRACTS",
                points=points,
                source=metadata,
            )
        )
    return indicators


def _infer_taxonomy_from_file(filename: str, raw_bytes: bytes) -> TaxonomyScope:
    """Infer whether a SEPE snapshot represents CNO-11 occupations or CNAE-09 divisions."""
    name_lower = filename.lower()
    if "cnae" in name_lower or "actividad" in name_lower:
        return TaxonomyScope.IT_SECTOR_NACE_J62
    if "cno" in name_lower or "ocupacion" in name_lower:
        return TaxonomyScope.ICT_SPECIALISTS_ISCO
    rows = _read_tabular_rows(raw_bytes, filename)
    if rows:
        try:
            idx = _locate_header_index(rows)
            joined = " ".join(_normalize_header(c) for c in rows[idx])
            if "cnae" in joined or "actividad" in joined:
                return TaxonomyScope.IT_SECTOR_NACE_J62
        except IngestionError:
            pass
    return TaxonomyScope.ICT_SPECIALISTS_ISCO


class SepeClient:
    """Client for downloading and parsing official SEPE Datos del Paro CSV/XLSX datasets."""

    def __init__(self, http_client: OfficialHttpClient | None = None) -> None:
        self._http = http_client or OfficialHttpClient()

    def fetch_from_urls(
        self,
        input_dir: Path,
        urls: Sequence[str],
        *,
        window_years: int = 5,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Download allowlisted official SEPE CSV/XLSX files and persist untouched snapshots."""
        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []
        for url in urls:
            payload = self._http.get(url)
            filename = Path(url.split("?", 1)[0]).name or "sepe_datos.csv"
            taxonomy = _infer_taxonomy_from_file(filename, payload.content)
            dataset_id = Path(filename).stem.lower()
            metadata = manifest.write_snapshot(
                source=DataSource.SEPE,
                filename=filename,
                raw_bytes=payload.content,
                dataset_id=dataset_id,
                title=f"SEPE Datos del Paro — {filename}",
                taxonomy=taxonomy,
                official_url=SEPE_OPEN_DATA_PORTAL,
                api_url=payload.url,
                retrieved_at=payload.retrieved_at,
                http_status=payload.status_code,
                transport="http",
            )
            indicators = _build_monthly_indicators(
                payload.content, filename, metadata, window_years=window_years
            )
            results.append((metadata, indicators))
        return results

    def ingest_local_files(
        self,
        input_dir: Path,
        *,
        window_years: int = 5,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Ingest official SEPE CSV/XLSX files already placed inside ``.input/sepe/``."""
        sepe_dir = input_dir / DataSource.SEPE.value
        if not sepe_dir.is_dir():
            return []

        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []
        for file_path in sorted(sepe_dir.iterdir()):
            if (
                not file_path.is_file()
                or file_path.name.startswith(".")
                or file_path.suffix.lower() not in (".csv", ".xlsx", ".xlsm")
            ):
                continue
            raw_bytes = file_path.read_bytes()
            taxonomy = _infer_taxonomy_from_file(file_path.name, raw_bytes)
            dataset_id = file_path.stem.lower()
            metadata = manifest.write_snapshot(
                source=DataSource.SEPE,
                filename=file_path.name,
                raw_bytes=raw_bytes,
                dataset_id=dataset_id,
                title=f"SEPE Datos del Paro — {file_path.name}",
                taxonomy=taxonomy,
                official_url=SEPE_OPEN_DATA_PORTAL,
                api_url=f"{SEPE_BASE_URL}/{file_path.name}",
                retrieved_at=datetime.now(UTC),
                http_status=None,
                transport="local",
                notes="Ingested from local official SEPE file in .input/sepe/.",
            )
            indicators = _build_monthly_indicators(
                raw_bytes, file_path.name, metadata, window_years=window_years
            )
            results.append((metadata, indicators))
        return results
