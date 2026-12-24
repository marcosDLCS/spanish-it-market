"""SEPE Datos del Paro CSV/XLSX/XLS parser, catalog discovery, and HTTPS downloader."""

from __future__ import annotations

import csv
import io
import json
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final
from urllib.parse import urljoin

import openpyxl

from src.domain.exceptions import IngestionError, ValidationError
from src.domain.models import MarketIndicator, SourceMetadata, TimeSeriesPoint
from src.domain.sources import (
    SEPE_CONTRATOS_INDEX_URL,
    SEPE_DATOS_GOB_CATALOG_URL,
    SEPE_EMPLEO_INDEX_URL,
    SEPE_IT_CNAE09_DIVISIONS,
    SEPE_IT_CNO11_PREFIXES,
    SEPE_IT_CNO11_SUBGROUPS,
    SPAIN_GEO_CODE,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
    validate_official_https_url,
)
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager
from src.ingestion.xls_reader import list_xls_sheet_names, read_xls_sheet_rows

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
_FILENAME_YM_RE = re.compile(r"_((?:20)\d{2})(0[1-9]|1[0-2])(?:_|\.)")
_OCCUPATION_XLS_NAME_RE = re.compile(r"sepe_(empleo|contratos)_((?:20)\d{2})_(0[1-9]|1[0-2])", re.I)
_HREF_RE = re.compile(r"""href=["']([^"']+)["']""", re.IGNORECASE)
_MONTHLY_PAGE_RE = re.compile(r"/(20\d{2})/([a-zñáéíóú]+)\.html$", re.IGNORECASE)
_EMPLEO_XLS_RE = re.compile(r"estad.*empleo.*\.xls$", re.IGNORECASE)
_CONTRATOS_ACUM_XLS_RE = re.compile(r"estad.*contratos.*acum.*\.xls$", re.IGNORECASE)
_CODE_DIGITS_RE = re.compile(r"(\d{2,4})")


@dataclass(frozen=True)
class SepeOccupationWorkbookRef:
    """Verified reference to an official SEPE monthly statistical .xls workbook."""

    kind: str  # "empleo" or "contratos"
    year: int
    month: int
    page_url: str
    xls_url: str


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


def _find_column(
    headers: dict[str, int],
    candidates: Sequence[str],
    *,
    exclude: Sequence[str] = (),
) -> int | None:
    for name in candidates:
        for header, idx in headers.items():
            if name in header and not any(ex in header for ex in exclude):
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


def _extract_filename_period(filename: str) -> tuple[int, int] | None:
    """Extract YYYYMM period embedded in SEPE filenames like *_202611_csv.csv."""
    match = _FILENAME_YM_RE.search(filename)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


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
    keywords = (
        "mes",
        "periodo",
        "fecha",
        "cno",
        "cnae",
        "aa.ee",
        "division",
        "indicadores",
        "ocupacion",
        "actividad",
        "parados",
        "paro",
        "contratos",
        "total",
    )
    for idx, row in enumerate(rows[:25]):
        joined = " ".join(_normalize_header(cell) for cell in row if cell)
        hits = sum(1 for kw in keywords if kw in joined)
        if hits >= 2 and len([c for c in row if c]) >= 3:
            return idx
    raise IngestionError("Could not locate a valid header row in SEPE dataset.")


def _sum_row_columns(
    data_row: Sequence[str],
    total_col: int | None,
    split_cols: Sequence[int],
) -> float | None:
    """Return total column value or sum non-null split columns (e.g. Hombres + Mujeres)."""
    if total_col is not None and total_col < len(data_row):
        return _parse_numeric(data_row[total_col])
    if not split_cols:
        return None
    found = False
    subtotal = 0.0
    for col in split_cols:
        if col < len(data_row):
            val = _parse_numeric(data_row[col])
            if val is not None:
                subtotal += val
                found = True
    return subtotal if found else None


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

    period_col = _find_column(
        header_map,
        ("codigo mes", "mes", "periodo", "fecha"),
        exclude=("meses", "duracion", "antiguedad", "parado", "contrato"),
    )
    filename_ym = _extract_filename_period(filename) if period_col is None else None
    cno_col = _find_column(header_map, ("cno", "ocupacion"))
    cnae_col = _find_column(header_map, ("cnae", "aa.ee", "division", "actividad", "seccion"))

    sex_age_excludes = (
        "hombres",
        "mujeres",
        "joven",
        "anos",
        "mayores",
        "meses",
        "espanol",
        "extranj",
        "indefin",
        "tempor",
    )
    unemp_total_col = _find_column(
        header_map,
        ("total paro", "paro registrado", "paro"),
        exclude=sex_age_excludes,
    )
    unemp_male_col = _find_column(header_map, ("parados hombres",))
    unemp_female_col = _find_column(header_map, ("parados mujeres",))
    unemp_split_cols = tuple(c for c in (unemp_male_col, unemp_female_col) if c is not None)

    contract_total_col = _find_column(
        header_map,
        ("total contrato", "contratos"),
        exclude=sex_age_excludes,
    )
    contract_male_col = _find_column(header_map, ("contratos hombres",))
    contract_female_col = _find_column(header_map, ("contratos mujeres",))
    contract_split_cols = tuple(
        c for c in (contract_male_col, contract_female_col) if c is not None
    )

    is_cno_scope = metadata.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
    code_col = cno_col if is_cno_scope else cnae_col
    if code_col is None or (period_col is None and filename_ym is None):
        return []

    unemp_totals: dict[tuple[int, int], float] = defaultdict(float)
    contract_totals: dict[tuple[int, int], float] = defaultdict(float)
    max_year = 0

    for data_row in rows[header_idx + 1 :]:
        if len(data_row) <= code_col:
            continue
        code = _extract_leading_code(data_row[code_col])
        if is_cno_scope:
            if not any(code.startswith(prefix) for prefix in SEPE_IT_CNO11_PREFIXES):
                continue
        else:
            if not any(code.startswith(div) for div in SEPE_IT_CNAE09_DIVISIONS):
                continue

        if period_col is not None:
            if len(data_row) <= period_col:
                continue
            ym = _parse_year_month(data_row[period_col])
        else:
            ym = filename_ym
        if ym is None:
            continue
        year, month = ym
        if year > max_year:
            max_year = year

        unemp_val = _sum_row_columns(data_row, unemp_total_col, unemp_split_cols)
        if unemp_val is not None:
            unemp_totals[(year, month)] += unemp_val

        contract_val = _sum_row_columns(data_row, contract_total_col, contract_split_cols)
        if contract_val is not None:
            contract_totals[(year, month)] += contract_val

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
    if "cnae" in name_lower or "actividad" in name_lower or "_por_ae_" in name_lower:
        return TaxonomyScope.IT_SECTOR_NACE_J62
    if "cno" in name_lower or "ocupacion" in name_lower:
        return TaxonomyScope.ICT_SPECIALISTS_ISCO
    rows = _read_tabular_rows(raw_bytes, filename)
    if rows:
        try:
            idx = _locate_header_index(rows)
            joined = " ".join(_normalize_header(c) for c in rows[idx])
            if (
                "cnae" in joined
                or "aa.ee" in joined
                or "division" in joined
                or "actividad" in joined
            ):
                return TaxonomyScope.IT_SECTOR_NACE_J62
        except IngestionError:
            pass
    return TaxonomyScope.ICT_SPECIALISTS_ISCO


def _extract_dataset_title(item: Mapping[str, object]) -> str:
    title = item.get("title", "")
    if isinstance(title, list) and title:
        first = title[0]
        if isinstance(first, Mapping):
            return str(first.get("_value", ""))
    return str(title)


def _infer_occupation_xls_meta(
    raw_bytes: bytes,
    filename: str,
    metadata: SourceMetadata,
) -> tuple[str, int, int]:
    """Infer ('empleo'|'contratos', year, month) from filename, dataset_id, or sheets."""
    for candidate in (filename, metadata.dataset_id):
        match = _OCCUPATION_XLS_NAME_RE.search(candidate)
        if match:
            return match.group(1).lower(), int(match.group(2)), int(match.group(3))

    sheets = [s.strip().upper() for s in list_xls_sheet_names(raw_bytes)]
    kind = "contratos" if "2.3A" in sheets and "1.3" not in sheets else "empleo"
    ym = _extract_filename_period(filename) or _parse_year_month(filename)
    if ym is None:
        return kind, metadata.retrieved_at.year, metadata.retrieved_at.month
    return kind, ym[0], ym[1]


def _find_xls_value_column(rows: Sequence[Sequence[str | float]], kind: str) -> int:
    """Locate PARADOS (Sheet 1.3) or TOTAL (Sheet 2.3A) column index from header rows."""
    header_window = rows[:15]
    # Exact match pass avoids matching title banner rows containing "TOTAL" or "PARADOS".
    for row in header_window:
        normalized_cells = [_normalize_header(str(c)) for c in row]
        target = "parados" if kind == "empleo" else "total"
        for idx, text in enumerate(normalized_cells):
            if text == target:
                return idx
    for row in header_window:
        normalized_cells = [_normalize_header(str(c)) for c in row]
        if kind == "empleo":
            for idx, text in enumerate(normalized_cells):
                if "parados" in text and "no parados" not in text:
                    return idx
        else:
            for idx, text in enumerate(normalized_cells):
                if (
                    "total" in text
                    and "inicial" not in text
                    and "indefin" not in text
                    and "tempor" not in text
                ):
                    return idx
    raise IngestionError(f"Could not locate value column in SEPE '{kind}' occupation worksheet.")


def parse_sepe_occupation_xls(
    raw_bytes: bytes,
    filename: str,
    metadata: SourceMetadata,
) -> list[MarketIndicator]:
    """Parse CNO-11 ICT subgroups 27 & 38 from an official SEPE BIFF8 .xls workbook."""
    kind, year, month = _infer_occupation_xls_meta(raw_bytes, filename, metadata)
    if kind == "contratos":
        sheet_name = "2.3A"
        metric_key = "contratos_registrados"
        unit = "CONTRACTS"
        base_label = "SEPE registered contracts (CNO-11 ICT occupations)"
    else:
        sheet_name = "1.3"
        metric_key = "paro_registrado"
        unit = "PERSONS"
        base_label = "SEPE registered unemployment (CNO-11 ICT occupations)"

    rows = read_xls_sheet_rows(raw_bytes, sheet_name)
    if not rows:
        return []
    value_col = _find_xls_value_column(rows, kind)

    values_by_subgroup: dict[str, float] = {}
    for row in rows:
        if len(row) <= value_col:
            continue
        code_found = ""
        row_text = ""
        for col_idx in (0, 1):
            if col_idx >= len(row):
                continue
            cell_str = str(row[col_idx]).strip()
            if not cell_str:
                continue
            if not row_text:
                row_text = _normalize_header(cell_str)
            else:
                row_text = f"{row_text} {_normalize_header(cell_str)}"
            if not code_found:
                candidate = _extract_leading_code(cell_str)
                if candidate in SEPE_IT_CNO11_SUBGROUPS:
                    code_found = candidate
        if code_found not in SEPE_IT_CNO11_SUBGROUPS or "tecnolog" not in row_text:
            continue
        val = _parse_numeric(row[value_col])
        if val is not None:
            values_by_subgroup[code_found] = val

    if not values_by_subgroup:
        return []

    period_str = f"{year:04d}-{month:02d}"
    frequency = PeriodFrequency.ANNUAL if month == 12 else PeriodFrequency.MONTHLY
    status = PeriodStatus.FINAL if month == 12 else PeriodStatus.INCOMPLETE

    def _make_indicator(ind_id: str, label: str, val: float) -> MarketIndicator:
        return MarketIndicator(
            indicator_id=ind_id,
            label=label,
            taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
            frequency=frequency,
            unit=unit,
            points=(
                TimeSeriesPoint(
                    period=period_str,
                    year=year,
                    subperiod=month,
                    frequency=frequency,
                    geo=SPAIN_GEO_CODE,
                    value=round(val, 2),
                    unit=unit,
                    status=status,
                    taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
                ),
            ),
            source=metadata,
        )

    indicators: list[MarketIndicator] = []
    for subgroup in SEPE_IT_CNO11_SUBGROUPS:
        if subgroup in values_by_subgroup:
            indicators.append(
                _make_indicator(
                    f"sepe_{metadata.dataset_id}_{metric_key}_cno{subgroup}",
                    f"{base_label} — CNO-11 {subgroup}",
                    values_by_subgroup[subgroup],
                )
            )
    if all(sg in values_by_subgroup for sg in SEPE_IT_CNO11_SUBGROUPS):
        total = sum(values_by_subgroup[sg] for sg in SEPE_IT_CNO11_SUBGROUPS)
        indicators.append(
            _make_indicator(
                f"sepe_{metadata.dataset_id}_{metric_key}",
                f"{base_label} — CNO-11 27+38",
                total,
            )
        )
    return indicators


def _extract_monthly_pages(html_text: str, index_url: str) -> dict[tuple[int, int], str]:
    """Extract (year, month) -> verified official monthly page URL pairs from SEPE HTML."""
    pages: dict[tuple[int, int], str] = {}
    for href in _HREF_RE.findall(html_text):
        cleaned = href.strip()
        match = _MONTHLY_PAGE_RE.search(cleaned.split("?", 1)[0])
        if not match:
            continue
        year = int(match.group(1))
        month_norm = _normalize_header(match.group(2))
        month = _SPANISH_MONTHS.get(month_norm)
        if month is None:
            continue
        full_url = urljoin(index_url, cleaned)
        try:
            validated = validate_official_https_url(full_url)
        except ValidationError:
            continue
        pages[(year, month)] = validated
    return pages


def _select_target_periods(
    available_periods: Sequence[tuple[int, int]],
    *,
    window_years: int,
) -> list[tuple[int, int]]:
    """Select latest `window_years` December releases plus latest month of any newer year."""
    if not available_periods:
        return []
    dec_years = sorted({y for y, m in available_periods if m == 12})
    selected: list[tuple[int, int]] = []
    if dec_years:
        target_dec = dec_years[-max(1, window_years) :]
        selected.extend((y, 12) for y in target_dec)
        max_dec_year = target_dec[-1]
        newer = sorted(ym for ym in available_periods if ym[0] > max_dec_year)
        if newer:
            selected.append(newer[-1])
    else:
        selected.append(max(available_periods))
    return sorted(set(selected))


def _extract_workbook_xls_url(html_text: str, page_url: str, kind: str) -> str | None:
    """Locate the official SEPE .xls workbook link inside a monthly statistics page."""
    pattern = _EMPLEO_XLS_RE if kind == "empleo" else _CONTRATOS_ACUM_XLS_RE
    for href in _HREF_RE.findall(html_text):
        cleaned = href.strip()
        path_only = cleaned.split("?", 1)[0]
        filename = Path(path_only).name
        if not pattern.search(filename):
            continue
        fname_lower = filename.lower()
        if kind == "empleo" and any(
            skip in fname_lower for skip in ("resumen", "provincia", "ccaa")
        ):
            continue
        full_url = urljoin(page_url, cleaned)
        try:
            return validate_official_https_url(full_url)
        except ValidationError:
            continue
    return None


class SepeClient:
    """Client for discovering, downloading, and parsing official SEPE Datos del Paro datasets."""

    def __init__(self, http_client: OfficialHttpClient | None = None) -> None:
        self._http = http_client or OfficialHttpClient()

    def discover_official_occupation_xls_urls(
        self,
        *,
        window_years: int = 5,
    ) -> list[SepeOccupationWorkbookRef]:
        """Discover 5-year December + latest YTD official SEPE CNO-11 .xls workbooks."""
        refs: list[SepeOccupationWorkbookRef] = []
        with self._http:
            for kind, index_url in (
                ("empleo", SEPE_EMPLEO_INDEX_URL),
                ("contratos", SEPE_CONTRATOS_INDEX_URL),
            ):
                index_payload = self._http.get(index_url, headers={"Accept": "text/html, */*"})
                index_html = index_payload.content.decode("utf-8", errors="replace")
                pages = _extract_monthly_pages(index_html, index_url)
                targets = _select_target_periods(list(pages), window_years=window_years)
                page_urls = [(year, month, pages[(year, month)]) for year, month in targets]
                if len(page_urls) <= 1:
                    fetched_pages = [
                        (
                            year,
                            month,
                            page_url,
                            self._http.get(page_url, headers={"Accept": "text/html, */*"}),
                        )
                        for year, month, page_url in page_urls
                    ]
                else:
                    workers = min(4, len(page_urls))

                    def _fetch_page(
                        item: tuple[int, int, str],
                    ) -> tuple[int, int, str, bytes]:
                        yr, mo, url = item
                        res = self._http.get(url, headers={"Accept": "text/html, */*"})
                        return yr, mo, url, res.content

                    with ThreadPoolExecutor(max_workers=workers) as pool:
                        raw_pages = list(pool.map(_fetch_page, page_urls))
                    for year, month, page_url, raw_html in raw_pages:
                        page_html = raw_html.decode("utf-8", errors="replace")
                        xls_url = _extract_workbook_xls_url(page_html, page_url, kind)
                        if xls_url is not None:
                            refs.append(
                                SepeOccupationWorkbookRef(
                                    kind=kind,
                                    year=year,
                                    month=month,
                                    page_url=page_url,
                                    xls_url=xls_url,
                                )
                            )
                    continue

                for year, month, page_url, page_payload in fetched_pages:
                    page_html = page_payload.content.decode("utf-8", errors="replace")
                    xls_url = _extract_workbook_xls_url(page_html, page_url, kind)
                    if xls_url is not None:
                        refs.append(
                            SepeOccupationWorkbookRef(
                                kind=kind,
                                year=year,
                                month=month,
                                page_url=page_url,
                                xls_url=xls_url,
                            )
                        )
        refs.sort(key=lambda r: (r.kind, r.year, r.month))
        return refs

    def fetch_occupation_workbooks(
        self,
        input_dir: Path,
        refs: Sequence[SepeOccupationWorkbookRef],
        *,
        max_workers: int = 4,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Download official SEPE .xls occupation workbooks untouched and parse CNO-11 27 & 38.

        Uses a bounded thread pool (max 4 workers) while preserving deterministic ``refs`` order.
        """
        if not refs:
            return []
        bounded_workers = max(1, min(4, max_workers, len(refs)))
        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []

        with self._http:
            if bounded_workers == 1:
                payloads = [
                    self._http.get(ref.xls_url, headers={"Accept": "application/vnd.ms-excel, */*"})
                    for ref in refs
                ]
            else:
                with ThreadPoolExecutor(max_workers=bounded_workers) as pool:
                    payloads = list(
                        pool.map(
                            lambda r: self._http.get(
                                r.xls_url,
                                headers={"Accept": "application/vnd.ms-excel, */*"},
                            ),
                            refs,
                        )
                    )

        for ref, payload in zip(refs, payloads, strict=True):
            filename = f"sepe_{ref.kind}_{ref.year:04d}_{ref.month:02d}.xls"
            dataset_id = Path(filename).stem.lower()
            scope_title = (
                "registered unemployment (Sheet 1.3)"
                if ref.kind == "empleo"
                else "cumulative contracts (Sheet 2.3A)"
            )
            metadata = manifest.write_snapshot(
                source=DataSource.SEPE,
                filename=filename,
                raw_bytes=payload.content,
                dataset_id=dataset_id,
                title=f"SEPE CNO-11 ICT {scope_title} — {ref.year:04d}-{ref.month:02d}",
                taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
                official_url=ref.page_url,
                api_url=payload.url,
                retrieved_at=payload.retrieved_at,
                http_status=payload.status_code,
                transport="http",
            )
            indicators = parse_sepe_occupation_xls(payload.content, filename, metadata)
            results.append((metadata, indicators))
        return results

    def discover_official_ae_csv_urls(self, *, window_years: int = 5) -> list[str]:
        """Discover monthly SEPE economic-activity CSV URLs from datos.gob.es (EA0041513)."""
        payload = self._http.get(
            SEPE_DATOS_GOB_CATALOG_URL,
            params={"_pageSize": 50},
            headers={"Accept": "application/json"},
        )
        try:
            decoded: object = json.loads(payload.content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise IngestionError(f"Invalid JSON from datos.gob.es SEPE catalog: {exc}") from exc
        if not isinstance(decoded, Mapping):
            return []
        result = decoded.get("result")
        if not isinstance(result, Mapping):
            return []
        items = result.get("items")
        if not isinstance(items, list):
            return []

        discovered: list[tuple[int, str]] = []
        max_year = 0
        for item in items:
            if not isinstance(item, Mapping):
                continue
            title = _normalize_header(_extract_dataset_title(item))
            if "actividad econ" not in title:
                continue
            dists = item.get("distribution")
            dist_list = (
                [dists]
                if isinstance(dists, Mapping)
                else (dists if isinstance(dists, list) else [])
            )
            for dist in dist_list:
                if not isinstance(dist, Mapping):
                    continue
                raw_url = dist.get("accessURL")
                if not isinstance(raw_url, str) or not raw_url.lower().endswith(".csv"):
                    continue
                try:
                    valid_url = validate_official_https_url(raw_url)
                except ValidationError:
                    continue
                ym = _extract_filename_period(Path(valid_url).name)
                year = ym[0] if ym else 0
                if year > max_year:
                    max_year = year
                discovered.append((year, valid_url))

        if not discovered:
            return []
        min_year = max_year - max(window_years, 1) + 1 if max_year > 0 else 0
        urls = {url for year, url in discovered if year == 0 or year >= min_year}
        return sorted(urls)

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
            suffix = file_path.suffix.lower()
            if (
                not file_path.is_file()
                or file_path.name.startswith(".")
                or suffix not in (".csv", ".xlsx", ".xlsm", ".xls")
            ):
                continue
            raw_bytes = file_path.read_bytes()
            taxonomy = (
                TaxonomyScope.ICT_SPECIALISTS_ISCO
                if suffix == ".xls"
                else _infer_taxonomy_from_file(file_path.name, raw_bytes)
            )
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
            indicators = (
                parse_sepe_occupation_xls(raw_bytes, file_path.name, metadata)
                if suffix == ".xls"
                else _build_monthly_indicators(
                    raw_bytes, file_path.name, metadata, window_years=window_years
                )
            )
            results.append((metadata, indicators))
        return results
