"""Eurostat Dissemination JSON-stat 2.0 client for EU-27 IT labour-market series."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Final

from src.domain.exceptions import IngestionError
from src.domain.models import MarketIndicator, SourceMetadata, TimeSeriesPoint
from src.domain.sources import (
    EU27_AGGREGATE_CODE,
    EU27_MEMBER_CODES,
    SPAIN_GEO_CODE,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
)
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager

EUROSTAT_API_BASE: Final[str] = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
)
EUROSTAT_PORTAL_TEMPLATE: Final[str] = (
    "https://ec.europa.eu/eurostat/databrowser/view/{dataset_code}/default/table"
)
EUROSTAT_ICT_DATASET: Final[str] = "isoc_sks_itspt"
EUROSTAT_ICT_SEX_DATASET: Final[str] = "isoc_sks_itsps"
EUROSTAT_SECTOR_DATASET: Final[str] = "lfsa_egan2"
EUROSTAT_LABOUR_COST_DATASET: Final[str] = "lc_lci_lev"


def _benchmark_geos() -> tuple[str, ...]:
    """Return deduplicated geo list covering ES, EU27_2020, and all 27 EU member states."""
    ordered: list[str] = []
    for code in (SPAIN_GEO_CODE, EU27_AGGREGATE_CODE, *EU27_MEMBER_CODES):
        if code not in ordered:
            ordered.append(code)
    return tuple(ordered)


def decode_jsonstat_cube(payload: Mapping[str, object]) -> list[dict[str, object]]:
    """Decode a JSON-stat 2.0 dataset into flat observation dictionaries.

    Handles both sparse (dict keyed by flat-index strings) and dense (list) ``value``
    representations and preserves Eurostat ``status`` flags (e.g. ``"p"`` provisional).
    """
    dim_ids_raw = payload.get("id")
    sizes_raw = payload.get("size")
    dimensions_raw = payload.get("dimension")
    values_raw = payload.get("value")

    if (
        not isinstance(dim_ids_raw, list)
        or not isinstance(sizes_raw, list)
        or not isinstance(dimensions_raw, Mapping)
    ):
        raise IngestionError("Invalid JSON-stat 2.0 payload: missing 'id', 'size', or 'dimension'.")
    if len(dim_ids_raw) != len(sizes_raw) or not dim_ids_raw:
        raise IngestionError("Invalid JSON-stat 2.0 payload: mismatched 'id' and 'size' lengths.")

    dim_ids: list[str] = [str(d) for d in dim_ids_raw]
    sizes: list[int] = []
    for s in sizes_raw:
        if not isinstance(s, int) or isinstance(s, bool) or s <= 0:
            raise IngestionError(f"Invalid JSON-stat 2.0 dimension size: {s}")
        sizes.append(s)

    code_lists: list[list[str]] = []
    for dim_id, dim_size in zip(dim_ids, sizes, strict=True):
        dim_obj = dimensions_raw.get(dim_id)
        if not isinstance(dim_obj, Mapping):
            raise IngestionError(f"JSON-stat missing dimension object '{dim_id}'.")
        category = dim_obj.get("category")
        if not isinstance(category, Mapping):
            raise IngestionError(f"JSON-stat dimension '{dim_id}' missing 'category'.")
        index_obj = category.get("index")
        codes: list[str]
        if isinstance(index_obj, Mapping):
            pairs = sorted(
                ((str(code), int(pos)) for code, pos in index_obj.items()),
                key=lambda item: item[1],
            )
            codes = [code for code, _ in pairs]
        elif isinstance(index_obj, list):
            codes = [str(code) for code in index_obj]
        else:
            raise IngestionError(f"JSON-stat dimension '{dim_id}' missing valid 'category.index'.")
        if len(codes) != dim_size:
            raise IngestionError(
                f"JSON-stat dimension '{dim_id}' size mismatch: expected {dim_size}, got {len(codes)}."
            )
        code_lists.append(codes)

    strides: list[int] = [1] * len(sizes)
    for idx in range(len(sizes) - 2, -1, -1):
        strides[idx] = strides[idx + 1] * sizes[idx + 1]

    status_map: dict[int, str] = {}
    status_raw = payload.get("status")
    if isinstance(status_raw, Mapping):
        for k, v in status_raw.items():
            try:
                status_map[int(str(k))] = str(v)
            except ValueError:
                continue

    total_cells = math.prod(sizes)
    flat_values: list[tuple[int, float | None]] = []
    if isinstance(values_raw, Mapping):
        for k, v in values_raw.items():
            try:
                flat_idx = int(str(k))
            except ValueError:
                continue
            val = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            flat_values.append((flat_idx, val))
    elif isinstance(values_raw, list):
        for flat_idx, v in enumerate(values_raw):
            val = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            flat_values.append((flat_idx, val))
    elif values_raw is None:
        return []
    else:
        raise IngestionError("Invalid JSON-stat 2.0 'value' field type.")

    rows: list[dict[str, object]] = []
    for flat_idx, value in flat_values:
        if flat_idx < 0 or flat_idx >= total_cells:
            continue
        remainder = flat_idx
        row: dict[str, object] = {}
        for dim_idx, dim_id in enumerate(dim_ids):
            pos, remainder = divmod(remainder, strides[dim_idx])
            row[dim_id] = code_lists[dim_idx][pos]
        row["value"] = value
        row["status"] = status_map.get(flat_idx, "")
        rows.append(row)
    return rows


def _status_from_flag(flag: str) -> PeriodStatus:
    """Map Eurostat status flags to domain PeriodStatus values."""
    normalized = flag.strip().lower()
    if "p" in normalized:
        return PeriodStatus.PROVISIONAL
    return PeriodStatus.FINAL


def _parse_year(time_code: str) -> int | None:
    """Parse an annual Eurostat period string (e.g. '2025') into an int year."""
    clean = time_code.strip()
    if len(clean) == 4 and clean.isdigit():
        return int(clean)
    return None


def _build_indicators_from_rows(
    rows: list[dict[str, object]],
    metadata: SourceMetadata,
    *,
    dataset_code: str,
    unit_labels: Mapping[str, str],
    window_years: int,
    extra_group_dim: str | None = None,
) -> list[MarketIndicator]:
    """Group decoded JSON-stat rows by unit (and optional dimension), anchored to latest year."""
    grouped: dict[tuple[str, str], list[tuple[int, str, float | None, PeriodStatus]]] = {}
    max_year = 0

    for row in rows:
        time_raw = str(row.get("time", ""))
        year = _parse_year(time_raw)
        if year is None:
            continue
        geo = str(row.get("geo", "")).strip()
        unit = str(row.get("unit", "")).strip()
        if not geo or not unit:
            continue
        extra_val = str(row.get(extra_group_dim, "")).strip() if extra_group_dim else ""
        if extra_group_dim and not extra_val:
            continue
        value_raw = row.get("value")
        value = float(value_raw) if isinstance(value_raw, (int, float)) else None
        status = _status_from_flag(str(row.get("status", "")))
        grouped.setdefault((unit, extra_val), []).append((year, geo, value, status))
        if year > max_year:
            max_year = year

    if max_year == 0:
        return []
    min_year = max_year - max(window_years, 1) + 1

    indicators: list[MarketIndicator] = []
    for unit_code, extra_val in sorted(grouped):
        entries = sorted(
            (item for item in grouped[(unit_code, extra_val)] if item[0] >= min_year),
            key=lambda item: (item[0], item[1]),
        )
        points = tuple(
            TimeSeriesPoint(
                period=str(year),
                year=year,
                subperiod=None,
                frequency=PeriodFrequency.ANNUAL,
                geo=geo,
                value=value,
                unit=unit_code,
                status=status,
                taxonomy=metadata.taxonomy,
            )
            for year, geo, value, status in entries
        )
        if not points:
            continue
        if extra_val:
            label = unit_labels.get(
                f"{extra_val}:{unit_code}",
                unit_labels.get(unit_code, f"{dataset_code} ({extra_val} {unit_code})"),
            )
            ind_id = f"eurostat_{dataset_code}_{extra_val.lower()}_{unit_code.lower()}"
        else:
            label = unit_labels.get(unit_code, f"{dataset_code} ({unit_code})")
            ind_id = f"eurostat_{dataset_code}_{unit_code.lower()}"
        indicators.append(
            MarketIndicator(
                indicator_id=ind_id,
                label=label,
                taxonomy=metadata.taxonomy,
                frequency=PeriodFrequency.ANNUAL,
                unit=unit_code,
                points=points,
                source=metadata,
            )
        )
    return indicators


class EurostatClient:
    """Client for Eurostat Dissemination JSON-stat 2.0 API."""

    def __init__(self, http_client: OfficialHttpClient | None = None) -> None:
        self._http = http_client or OfficialHttpClient()

    def _fetch_dataset(
        self,
        input_dir: Path,
        *,
        dataset_code: str,
        title: str,
        taxonomy: TaxonomyScope,
        params: list[tuple[str, str | int]],
        unit_labels: Mapping[str, str],
        window_years: int,
        extra_group_dim: str | None = None,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        api_url = f"{EUROSTAT_API_BASE}/{dataset_code}"
        official_url = EUROSTAT_PORTAL_TEMPLATE.format(dataset_code=dataset_code)
        payload = self._http.get(api_url, params=params)

        try:
            decoded: object = json.loads(payload.content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise IngestionError(
                f"Invalid JSON-stat payload from Eurostat '{dataset_code}': {exc}"
            ) from exc
        if not isinstance(decoded, Mapping):
            raise IngestionError(f"Eurostat '{dataset_code}' response must be a JSON object.")

        manifest = ManifestManager(input_dir)
        metadata = manifest.write_snapshot(
            source=DataSource.EUROSTAT,
            filename=f"eurostat_{dataset_code}.json",
            raw_bytes=payload.content,
            dataset_id=dataset_code,
            title=title,
            taxonomy=taxonomy,
            official_url=official_url,
            api_url=payload.url,
            retrieved_at=payload.retrieved_at,
            http_status=payload.status_code,
            transport="http",
        )
        rows = decode_jsonstat_cube(decoded)
        indicators = _build_indicators_from_rows(
            rows,
            metadata,
            dataset_code=dataset_code,
            unit_labels=unit_labels,
            window_years=window_years,
            extra_group_dim=extra_group_dim,
        )
        return metadata, indicators

    def fetch_ict_specialists(
        self,
        input_dir: Path,
        window_years: int = 5,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Fetch annual ICT specialists (`isoc_sks_itspt`) for ES, EU-27, peers, and EU-27 rank."""
        params: list[tuple[str, str | int]] = [("format", "JSON"), ("lang", "EN")]
        for geo in _benchmark_geos():
            params.append(("geo", geo))
        for unit in ("THS", "PC_EMP"):
            params.append(("unit", unit))
        return self._fetch_dataset(
            input_dir,
            dataset_code=EUROSTAT_ICT_DATASET,
            title="Eurostat — Employed ICT specialists (ISCO-08)",
            taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
            params=params,
            unit_labels={
                "THS": "Employed ICT specialists (thousands)",
                "PC_EMP": "Employed ICT specialists (% of total employment)",
            },
            window_years=window_years,
        )

    def fetch_ict_specialists_by_sex(
        self,
        input_dir: Path,
        window_years: int = 5,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Fetch annual ICT specialists by sex (`isoc_sks_itsps`) for ES, EU-27, and EU-27 rank."""
        params: list[tuple[str, str | int]] = [("format", "JSON"), ("lang", "EN")]
        for geo in _benchmark_geos():
            params.append(("geo", geo))
        for sex in ("F", "M"):
            params.append(("sex", sex))
        for unit in ("PC", "THS"):
            params.append(("unit", unit))
        return self._fetch_dataset(
            input_dir,
            dataset_code=EUROSTAT_ICT_SEX_DATASET,
            title="Eurostat — Employed ICT specialists by sex (ISCO-08)",
            taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
            params=params,
            unit_labels={
                "F:PC": "Female share of ICT specialists (%)",
                "M:PC": "Male share of ICT specialists (%)",
                "F:THS": "Female employed ICT specialists (thousands)",
                "M:THS": "Male employed ICT specialists (thousands)",
            },
            window_years=window_years,
            extra_group_dim="sex",
        )

    def fetch_it_sector_employment(
        self,
        input_dir: Path,
        window_years: int = 5,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Fetch annual NACE Rev.2 Section J employment (`lfsa_egan2`) for ES and EU-27."""
        params: list[tuple[str, str | int]] = [
            ("format", "JSON"),
            ("lang", "EN"),
            ("nace_r2", "J"),
            ("sex", "T"),
            ("age", "Y15-64"),
            ("unit", "THS_PER"),
        ]
        for geo in _benchmark_geos():
            params.append(("geo", geo))
        return self._fetch_dataset(
            input_dir,
            dataset_code=EUROSTAT_SECTOR_DATASET,
            title="Eurostat — Employment in Information & Communication (NACE Rev.2 Section J)",
            taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
            params=params,
            unit_labels={
                "THS_PER": "Employed persons in NACE Rev.2 Section J (thousands)",
            },
            window_years=window_years,
        )

    def fetch_it_sector_labour_cost(
        self,
        input_dir: Path,
        window_years: int = 5,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Fetch annual NACE Rev.2 Section J hourly labour costs (`lc_lci_lev`, EUR/h)."""
        params: list[tuple[str, str | int]] = [
            ("format", "JSON"),
            ("lang", "EN"),
            ("nace_r2", "J"),
            ("lcstruct", "D1_D4_MD5"),
            ("lcstruct", "D11"),
            ("unit", "EUR"),
        ]
        for geo in _benchmark_geos():
            params.append(("geo", geo))
        return self._fetch_dataset(
            input_dir,
            dataset_code=EUROSTAT_LABOUR_COST_DATASET,
            title="Eurostat — Hourly labour cost levels (NACE Rev.2 Section J, EUR/h)",
            taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
            params=params,
            unit_labels={
                "D1_D4_MD5:EUR": "Total hourly labour cost — Section J (EUR/h)",
                "D11:EUR": "Hourly wages & salaries — Section J (EUR/h)",
            },
            window_years=window_years,
            extra_group_dim="lcstruct",
        )
