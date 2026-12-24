"""SEPE Datos del Paro CSV, XLSX, and BIFF8 .xls parsing and aggregation helpers."""

from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import openpyxl

from src.domain.exceptions import IngestionError
from src.domain.models import MarketIndicator, SourceMetadata, TimeSeriesPoint
from src.domain.sources import (
    SEPE_IT_CNAE09_DIVISIONS,
    SEPE_IT_CNO11_PREFIXES,
    SEPE_IT_CNO11_SUBGROUPS,
    SPAIN_GEO_CODE,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
)
from src.ingestion.sepe_discovery import SPANISH_MONTHS, normalize_header
from src.ingestion.xls_reader import list_xls_sheet_names, read_xls_sheet_rows

_SUPPORTED_ENCODINGS: Final[tuple[str, ...]] = ("utf-8-sig", "utf-8", "latin-1", "cp1252")
_SUPPORTED_DELIMITERS: Final[tuple[str, ...]] = (";", ",", "\t")
_PERIOD_YM_RE = re.compile(r"(\d{4})[-/_]?(\d{2})")
_FILENAME_YM_RE = re.compile(r"_((?:20)\d{2})(0[1-9]|1[0-2])(?:_|\.)")
_OCCUPATION_XLS_NAME_RE = re.compile(r"sepe_(empleo|contratos)_((?:20)\d{2})_(0[1-9]|1[0-2])", re.I)
_CODE_DIGITS_RE = re.compile(r"(\d{2,4})")


def find_column(
    headers: dict[str, int],
    candidates: Sequence[str],
    *,
    exclude: Sequence[str] = (),
) -> int | None:
    """Find the first header index containing any candidate token and no excluded token."""
    for name in candidates:
        for header, idx in headers.items():
            if name in header and not any(ex in header for ex in exclude):
                return idx
    return None


def parse_year_month(raw: str) -> tuple[int, int] | None:
    """Parse SEPE period strings like '202501', '2025-01', or 'Enero de 2025'."""
    text = raw.strip().lower()
    if not text:
        return None
    for month_name, month_num in SPANISH_MONTHS.items():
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


def extract_filename_period(filename: str) -> tuple[int, int] | None:
    """Extract YYYYMM period embedded in SEPE filenames like *_202611_csv.csv."""
    match = _FILENAME_YM_RE.search(filename)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def parse_numeric(raw: object) -> float | None:
    """Parse Spanish-formatted numbers (thousands dot, decimal comma) without fabricating nulls."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip()
    if not text or text in ("-", ".."):
        return None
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
        joined = " ".join(normalize_header(cell) for cell in row if cell)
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
        return parse_numeric(data_row[total_col])
    if not split_cols:
        return None
    found = False
    subtotal = 0.0
    for col in split_cols:
        if col < len(data_row):
            val = parse_numeric(data_row[col])
            if val is not None:
                subtotal += val
                found = True
    return subtotal if found else None


def build_monthly_indicators(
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
        normalize_header(col): idx for idx, col in enumerate(rows[header_idx]) if col.strip()
    }

    period_col = find_column(
        header_map,
        ("codigo mes", "mes", "periodo", "fecha"),
        exclude=("meses", "duracion", "antiguedad", "parado", "contrato"),
    )
    filename_ym = extract_filename_period(filename) if period_col is None else None
    cno_col = find_column(header_map, ("cno", "ocupacion"))
    cnae_col = find_column(header_map, ("cnae", "aa.ee", "division", "actividad", "seccion"))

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
    unemp_total_col = find_column(
        header_map, ("total paro", "paro registrado", "paro"), exclude=sex_age_excludes
    )
    unemp_split_cols = tuple(
        c
        for c in (
            find_column(header_map, ("parados hombres",)),
            find_column(header_map, ("parados mujeres",)),
        )
        if c is not None
    )
    contract_total_col = find_column(
        header_map, ("total contrato", "contratos"), exclude=sex_age_excludes
    )
    contract_split_cols = tuple(
        c
        for c in (
            find_column(header_map, ("contratos hombres",)),
            find_column(header_map, ("contratos mujeres",)),
        )
        if c is not None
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
        allowed = SEPE_IT_CNO11_PREFIXES if is_cno_scope else SEPE_IT_CNAE09_DIVISIONS
        if not any(code.startswith(prefix) for prefix in allowed):
            continue

        if period_col is not None:
            if len(data_row) <= period_col:
                continue
            ym = parse_year_month(data_row[period_col])
        else:
            ym = filename_ym
        if ym is None:
            continue
        year, month = ym
        max_year = max(max_year, year)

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
    for metric_key, unit, label, totals in (
        (
            "paro_registrado",
            "PERSONS",
            f"SEPE registered unemployment ({metadata.taxonomy.value})",
            unemp_totals,
        ),
        (
            "contratos_registrados",
            "CONTRACTS",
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
                unit=unit,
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
                unit=unit,
                points=points,
                source=metadata,
            )
        )
    return indicators


def infer_taxonomy_from_file(filename: str, raw_bytes: bytes) -> TaxonomyScope:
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
            joined = " ".join(normalize_header(c) for c in rows[idx])
            if any(tok in joined for tok in ("cnae", "aa.ee", "division", "actividad")):
                return TaxonomyScope.IT_SECTOR_NACE_J62
        except IngestionError:
            pass
    return TaxonomyScope.ICT_SPECIALISTS_ISCO


def _infer_occupation_xls_meta(
    raw_bytes: bytes,
    filename: str,
    metadata: SourceMetadata,
) -> tuple[str, int, int]:
    for candidate in (filename, metadata.dataset_id):
        match = _OCCUPATION_XLS_NAME_RE.search(candidate)
        if match:
            return match.group(1).lower(), int(match.group(2)), int(match.group(3))

    sheets = [s.strip().upper() for s in list_xls_sheet_names(raw_bytes)]
    kind = "contratos" if "2.3A" in sheets and "1.3" not in sheets else "empleo"
    ym = extract_filename_period(filename) or parse_year_month(filename)
    if ym is None:
        return kind, metadata.retrieved_at.year, metadata.retrieved_at.month
    return kind, ym[0], ym[1]


def _find_xls_value_column(rows: Sequence[Sequence[str | float]], kind: str) -> int:
    header_window = rows[:15]
    target = "parados" if kind == "empleo" else "total"
    for row in header_window:
        for idx, text in enumerate(normalize_header(str(c)) for c in row):
            if text == target:
                return idx
    for row in header_window:
        for idx, text in enumerate(normalize_header(str(c)) for c in row):
            if kind == "empleo":
                if "parados" in text and "no parados" not in text:
                    return idx
            elif "total" in text and not any(
                skip in text for skip in ("inicial", "indefin", "tempor")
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
        sheet_name, metric_key, unit = "2.3A", "contratos_registrados", "CONTRACTS"
        base_label = "SEPE registered contracts (CNO-11 ICT occupations)"
    else:
        sheet_name, metric_key, unit = "1.3", "paro_registrado", "PERSONS"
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
            row_text = (
                normalize_header(cell_str)
                if not row_text
                else f"{row_text} {normalize_header(cell_str)}"
            )
            if not code_found:
                candidate = _extract_leading_code(cell_str)
                if candidate in SEPE_IT_CNO11_SUBGROUPS:
                    code_found = candidate
        if code_found not in SEPE_IT_CNO11_SUBGROUPS or "tecnolog" not in row_text:
            continue
        val = parse_numeric(row[value_col])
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
