"""Orchestrator coordinating INE, SEPE, and Eurostat ingestion and manifest updates."""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from src.config import clear_directory
from src.domain.exceptions import ValidationError
from src.domain.models import MarketIndicator, ProvenanceManifest, SourceMetadata
from src.domain.sources import DataSource
from src.ingestion.eurostat import EurostatClient
from src.ingestion.http import OfficialHttpClient
from src.ingestion.ine_api import INE_EPA_OCCUPATION_TABLE_ID, IneApiClient
from src.ingestion.ine_mcp import IneMcpClient
from src.ingestion.manifest import ManifestManager
from src.ingestion.sepe import SepeClient

ALL_SOURCES: tuple[DataSource, ...] = (DataSource.INE, DataSource.SEPE, DataSource.EUROSTAT)
VALID_INE_TABLES: tuple[str, ...] = ("65134", "65123", "79281")
_SEPE_LOCAL_SUFFIXES: frozenset[str] = frozenset({".xls", ".xlsx", ".csv"})


def _has_local_sepe_files(sepe_dir: Path) -> bool:
    """Return True when official local SEPE tabular files already exist in ``.input/sepe/``."""
    if not sepe_dir.is_dir():
        return False
    return any(
        item.is_file() and item.suffix.lower() in _SEPE_LOCAL_SUFFIXES
        for item in sepe_dir.iterdir()
    )


def validate_ine_table_id(table_id: str) -> str:
    """Validate requested INE EPA table ID against the official supported catalogue."""
    cleaned = table_id.strip()
    if cleaned not in VALID_INE_TABLES:
        valid_str = ", ".join(VALID_INE_TABLES)
        raise ValidationError(f"Unsupported INE table ID '{table_id}'. Valid options: {valid_str}.")
    return cleaned


@dataclass(frozen=True)
class FetchItemResult:
    """Summary of a single fetched or skipped official dataset."""

    source: DataSource
    dataset_id: str
    taxonomy: str
    point_count: int
    sha256_short: str
    status: str
    metadata: SourceMetadata | None = None
    indicators: tuple[MarketIndicator, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class FetchSummary:
    """Aggregated outcome of a `sim fetch` execution."""

    manifest_path: Path | None
    manifest: ProvenanceManifest | None
    items: tuple[FetchItemResult, ...]


class FetchService:
    """High-level workflow fetching official datasets into .input/ with SHA-256 provenance."""

    def __init__(
        self,
        *,
        ine_api_client: IneApiClient | None = None,
        ine_mcp_client: IneMcpClient | None = None,
        sepe_client: SepeClient | None = None,
        eurostat_client: EurostatClient | None = None,
        http_client: OfficialHttpClient | None = None,
    ) -> None:
        shared_http = http_client or OfficialHttpClient()
        self._ine_api = ine_api_client or IneApiClient(http_client=shared_http)
        self._ine_mcp = ine_mcp_client
        self._sepe = sepe_client or SepeClient(http_client=shared_http)
        self._eurostat = eurostat_client or EurostatClient(http_client=shared_http)

    def fetch(
        self,
        input_dir: Path,
        *,
        sources: Sequence[DataSource] = ALL_SOURCES,
        window_years: int = 5,
        use_ine_mcp: bool = False,
        ine_mcp_url: str | None = None,
        ine_mcp_command: str = "uvx ine-mcp",
        ine_table_id: str = INE_EPA_OCCUPATION_TABLE_ID,
        sepe_urls: Sequence[str] = (),
        fresh: bool = False,
    ) -> FetchSummary:
        """Fetch selected official sources and persist merged ``.input/manifest.json``."""
        selected = tuple(dict.fromkeys(sources))
        if not selected:
            raise ValidationError("At least one data source must be selected.")
        if DataSource.INE in selected:
            ine_table_id = validate_ine_table_id(ine_table_id)

        if fresh:
            clear_directory(input_dir)
        else:
            for src in selected:
                if src is DataSource.SEPE:
                    sepe_dir = input_dir / src.value
                    if sepe_urls or not _has_local_sepe_files(sepe_dir):
                        clear_directory(sepe_dir)
                else:
                    clear_directory(input_dir / src.value)

        items: list[FetchItemResult] = []
        new_entries: list[SourceMetadata] = []

        with ExitStack() as stack:
            seen_http: set[int] = set()
            for client_obj in (self._ine_api, self._sepe, self._eurostat):
                http_obj = getattr(client_obj, "_http", None)
                if isinstance(http_obj, OfficialHttpClient) and id(http_obj) not in seen_http:
                    seen_http.add(id(http_obj))
                    stack.enter_context(http_obj)

            if DataSource.INE in selected:
                if use_ine_mcp:
                    mcp_client = self._ine_mcp or IneMcpClient(
                        mcp_url=ine_mcp_url,
                        mcp_command=ine_mcp_command,
                    )
                    meta, indicators = mcp_client.fetch_table(
                        input_dir,
                        table_id=ine_table_id,
                        window_years=window_years,
                    )
                    new_entries.append(meta)
                    items.append(_result_from_pair(meta, indicators))
                else:
                    meta, indicators = self._ine_api.fetch_table(
                        input_dir,
                        table_id=ine_table_id,
                        window_years=window_years,
                    )
                    new_entries.append(meta)
                    items.append(_result_from_pair(meta, indicators))
                    etcl_meta, etcl_indicators = self._ine_api.fetch_labour_cost_table(
                        input_dir,
                        window_years=window_years,
                    )
                    new_entries.append(etcl_meta)
                    items.append(_result_from_pair(etcl_meta, etcl_indicators))

            if DataSource.SEPE in selected:
                if sepe_urls:
                    sepe_pairs = self._sepe.fetch_from_urls(
                        input_dir,
                        sepe_urls,
                        window_years=window_years,
                    )
                else:
                    sepe_pairs = self._sepe.ingest_local_files(
                        input_dir,
                        window_years=window_years,
                    )
                    if not sepe_pairs:
                        discovered_refs = self._sepe.discover_official_occupation_xls_urls(
                            window_years=window_years
                        )
                        if discovered_refs:
                            sepe_pairs = self._sepe.fetch_occupation_workbooks(
                                input_dir,
                                discovered_refs,
                            )
                if sepe_pairs:
                    for meta, indicators in sepe_pairs:
                        new_entries.append(meta)
                        items.append(_result_from_pair(meta, indicators))
                else:
                    items.append(
                        FetchItemResult(
                            source=DataSource.SEPE,
                            dataset_id="paro_datos",
                            taxonomy="-",
                            point_count=0,
                            sha256_short="-",
                            status="SKIP",
                            note="No SEPE URL or local file found in .input/sepe/.",
                        )
                    )

            if DataSource.EUROSTAT in selected:
                for meta, indicators in (
                    self._eurostat.fetch_ict_specialists(input_dir, window_years=window_years),
                    self._eurostat.fetch_ict_specialists_by_sex(
                        input_dir, window_years=window_years
                    ),
                    self._eurostat.fetch_it_sector_employment(input_dir, window_years=window_years),
                    self._eurostat.fetch_it_sector_labour_cost(
                        input_dir, window_years=window_years
                    ),
                ):
                    new_entries.append(meta)
                    items.append(_result_from_pair(meta, indicators))

        manifest: ProvenanceManifest | None = None
        manifest_path: Path | None = None
        manager = ManifestManager(input_dir)
        if new_entries:
            replace_scope = ALL_SOURCES if fresh else selected
            manifest = manager.save_entries(new_entries, replace_sources=replace_scope)
            manifest_path = manager.manifest_path
        elif manager.manifest_path.is_file():
            try:
                manifest = manager.load()
                manifest_path = manager.manifest_path
            except ValidationError:
                manifest = None
                manifest_path = None

        return FetchSummary(
            manifest_path=manifest_path,
            manifest=manifest,
            items=tuple(items),
        )


def _result_from_pair(
    metadata: SourceMetadata,
    indicators: list[MarketIndicator],
) -> FetchItemResult:
    point_count = sum(len(ind.points) for ind in indicators)
    return FetchItemResult(
        source=metadata.source,
        dataset_id=metadata.dataset_id,
        taxonomy=metadata.taxonomy.value,
        point_count=point_count,
        sha256_short=metadata.sha256[:12],
        status="OK",
        metadata=metadata,
        indicators=tuple(indicators),
    )
