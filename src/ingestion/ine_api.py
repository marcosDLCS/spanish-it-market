"""Direct INE Tempus3 JSON API client and EPA Section J parser."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from src.domain.exceptions import IngestionError
from src.domain.models import MarketIndicator, SourceMetadata, TimeSeriesPoint
from src.domain.sources import (
    SPAIN_GEO_CODE,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
)
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager

INE_API_BASE: Final[str] = "https://servicios.ine.es/wstempus/js/ES"
INE_EPA_BRANCH_TABLE_ID: Final[str] = "65123"
INE_PORTAL_URL_TEMPLATE: Final[str] = "https://www.ine.es/jaxiT3/Tabla.htm?t={table_id}"

_QUARTER_BY_FK_PERIODO: Final[dict[int, int]] = {19: 1, 20: 2, 21: 3, 22: 4}
_QUARTER_TEXT_PATTERN = re.compile(r"T([1-4])", re.IGNORECASE)
_SECTION_J_PATTERN = re.compile(
    r"informaci[oó]n\s+y\s+comunicaciones|secci[oó]n\s+j|"
    r"telecomunicaciones,\s*programaci[oó]n\s+inform[aá]tica",
    re.IGNORECASE,
)
_DIV62_PATTERN = re.compile(
    r"programaci[oó]n,\s*consultor[ií]a\s+y\s+otras\s+actividades\s+relacionadas\s+con\s+la\s+inform[aá]tica|"
    r"\bcnae\s*(?:09|2009|25|2025)?\s*6[23]\b",
    re.IGNORECASE,
)
_EXCLUDE_BRANCH_PATTERN = re.compile(
    r"fabricaci[oó]n|radio\s+y\s+televisi[oó]n",
    re.IGNORECASE,
)
_SPECIFIC_SEX_PATTERN = re.compile(r"\b(hombres|mujeres)\b", re.IGNORECASE)
_PERCENT_PATTERN = re.compile(r"porcentaje|%", re.IGNORECASE)
_PROVISIONAL_PATTERN = re.compile(r"\bprovisional\b|\bavance\b|\(p\)", re.IGNORECASE)


def _extract_quarter(obs: dict[str, object]) -> int | None:
    """Resolve quarterly subperiod (1..4) from Tempus3 observation metadata."""
    fk_periodo = obs.get("FK_Periodo")
    if isinstance(fk_periodo, int) and not isinstance(fk_periodo, bool):
        mapped = _QUARTER_BY_FK_PERIODO.get(fk_periodo)
        if mapped is not None:
            return mapped
    t3_periodo = obs.get("T3_Periodo")
    if isinstance(t3_periodo, str):
        match = _QUARTER_TEXT_PATTERN.search(t3_periodo)
        if match:
            return int(match.group(1))
    return None


def _detect_status(obs: dict[str, object]) -> PeriodStatus:
    """Identify provisional observations from Tempus3 flags or notes."""
    for key in ("Notas", "Nota", "T3_TipoDato"):
        raw = obs.get(key)
        if isinstance(raw, str) and _PROVISIONAL_PATTERN.search(raw):
            return PeriodStatus.PROVISIONAL
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    text = str(item.get("Texto", ""))
                    if _PROVISIONAL_PATTERN.search(text):
                        return PeriodStatus.PROVISIONAL
    fk_tipo = obs.get("FK_TipoDato")
    if isinstance(fk_tipo, int) and fk_tipo in (2, 3):
        return PeriodStatus.PROVISIONAL
    return PeriodStatus.FINAL


def _coerce_float(raw: object) -> float | None:
    """Convert numeric values to float without fabricating missing entries."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        cleaned = raw.strip().replace(",", ".")
        if not cleaned or cleaned in (".", "..", "-", ":"):
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def parse_ine_epa_payload(
    raw_bytes: bytes,
    metadata: SourceMetadata,
    window_years: int = 5,
) -> list[MarketIndicator]:
    """Parse unaltered INE Tempus3 JSON bytes into IT-sector MarketIndicators.

    Preserves missing values as ``None`` and flags provisional periods explicitly.
    Anchors the rolling window dynamically to the latest published year in the payload.
    """
    try:
        decoded: object = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IngestionError(
            f"Invalid INE JSON payload for table '{metadata.dataset_id}': {exc}"
        ) from exc

    if isinstance(decoded, dict) and "status" in decoded and "Data" not in decoded:
        raise IngestionError(
            f"INE API returned error status for table '{metadata.dataset_id}': {decoded['status']}"
        )
    if not isinstance(decoded, list):
        raise IngestionError(
            f"Expected list of series from INE table '{metadata.dataset_id}', got {type(decoded).__name__}."
        )

    matched_series: list[
        tuple[str, str, str, list[tuple[int, int, float | None, PeriodStatus]]]
    ] = []
    max_year = 0

    for series_obj in decoded:
        if not isinstance(series_obj, dict):
            continue
        name = str(series_obj.get("Nombre", "")).strip()
        if not name or _EXCLUDE_BRANCH_PATTERN.search(name):
            continue
        if _SECTION_J_PATTERN.search(name):
            branch_tag = "secj"
        elif _DIV62_PATTERN.search(name):
            branch_tag = "div62"
        else:
            continue
        if _SPECIFIC_SEX_PATTERN.search(name):
            continue

        unit = "PC_EMP" if _PERCENT_PATTERN.search(name) else "THS_PER"
        data_rows = series_obj.get("Data")
        if not isinstance(data_rows, list):
            continue

        obs_list: list[tuple[int, int, float | None, PeriodStatus]] = []
        for obs in data_rows:
            if not isinstance(obs, dict):
                continue
            year_raw = obs.get("Anyo")
            if not isinstance(year_raw, int) or isinstance(year_raw, bool):
                continue
            quarter = _extract_quarter(obs)
            if quarter is None:
                continue
            secret = bool(obs.get("Secreto", False))
            value = None if secret else _coerce_float(obs.get("Valor"))
            status = _detect_status(obs)
            obs_list.append((year_raw, quarter, value, status))
            if year_raw > max_year:
                max_year = year_raw

        if obs_list:
            matched_series.append((branch_tag, name, unit, obs_list))

    if not matched_series or max_year == 0:
        return []

    min_year = max_year - max(window_years, 1) + 1
    indicators: list[MarketIndicator] = []
    for idx, (branch_tag, name, unit, obs_list) in enumerate(matched_series, start=1):
        filtered = sorted(
            (row for row in obs_list if row[0] >= min_year),
            key=lambda row: (row[0], row[1]),
        )
        points = tuple(
            TimeSeriesPoint(
                period=f"{year}Q{quarter}",
                year=year,
                subperiod=quarter,
                frequency=PeriodFrequency.QUARTERLY,
                geo=SPAIN_GEO_CODE,
                value=value,
                unit=unit,
                status=status,
                taxonomy=metadata.taxonomy,
            )
            for year, quarter, value, status in filtered
        )
        if not points:
            continue
        suffix = "pct" if unit == "PC_EMP" else "ths"
        indicators.append(
            MarketIndicator(
                indicator_id=f"ine_{metadata.dataset_id}_{branch_tag}_{suffix}_{idx}",
                label=name,
                taxonomy=metadata.taxonomy,
                frequency=PeriodFrequency.QUARTERLY,
                unit=unit,
                points=points,
                source=metadata,
            )
        )

    return indicators


class IneApiClient:
    """Default direct HTTP client for the official INE Tempus3 JSON API."""

    def __init__(self, http_client: OfficialHttpClient | None = None) -> None:
        self._http = http_client or OfficialHttpClient()

    def fetch_table(
        self,
        input_dir: Path,
        table_id: str = INE_EPA_BRANCH_TABLE_ID,
        window_years: int = 5,
        tv_filters: Sequence[str] = (),
        taxonomy: TaxonomyScope = TaxonomyScope.IT_SECTOR_NACE_J62,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Download raw Tempus3 JSON, persist untouched snapshot, and parse indicators."""
        api_url = f"{INE_API_BASE}/DATOS_TABLA/{table_id}"
        official_url = INE_PORTAL_URL_TEMPLATE.format(table_id=table_id)
        params: list[tuple[str, str | int]] = [("nult", max(window_years, 1) * 4 + 4)]
        for tv in tv_filters:
            params.append(("tv", tv))

        payload = self._http.get(api_url, params=params)
        manifest = ManifestManager(input_dir)
        metadata = manifest.write_snapshot(
            source=DataSource.INE,
            filename=f"ine_table_{table_id}.json",
            raw_bytes=payload.content,
            dataset_id=table_id,
            title=f"INE Tempus3 table {table_id} (EPA IT sector)",
            taxonomy=taxonomy,
            official_url=official_url,
            api_url=payload.url,
            retrieved_at=payload.retrieved_at,
            http_status=payload.status_code,
            transport="http",
        )
        indicators = parse_ine_epa_payload(payload.content, metadata, window_years=window_years)
        return metadata, indicators
