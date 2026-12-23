"""Orchestrator coordinating INE, SEPE, and Eurostat ingestion and manifest updates."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from src.config import clear_directory
from src.domain.exceptions import ValidationError
from src.domain.models import MarketIndicator, ProvenanceManifest, SourceMetadata
from src.domain.sources import DataSource
from src.ingestion.eurostat import EurostatClient
from src.ingestion.ine_api import INE_EPA_BRANCH_TABLE_ID, IneApiClient
from src.ingestion.ine_mcp import IneMcpClient
from src.ingestion.manifest import ManifestManager
from src.ingestion.sepe import SepeClient

ALL_SOURCES: tuple[DataSource, ...] = (DataSource.INE, DataSource.SEPE, DataSource.EUROSTAT)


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
    ) -> None:
        self._ine_api = ine_api_client or IneApiClient()
        self._ine_mcp = ine_mcp_client
        self._sepe = sepe_client or SepeClient()
        self._eurostat = eurostat_client or EurostatClient()

    def fetch(
        self,
        input_dir: Path,
        *,
        sources: Sequence[DataSource] = ALL_SOURCES,
        window_years: int = 5,
        use_ine_mcp: bool = False,
        ine_mcp_url: str | None = None,
        ine_mcp_command: str = "uvx ine-mcp",
        ine_table_id: str = INE_EPA_BRANCH_TABLE_ID,
        sepe_urls: Sequence[str] = (),
    ) -> FetchSummary:
        """Fetch selected official sources and persist merged ``.input/manifest.json``."""
        selected = tuple(dict.fromkeys(sources))
        if not selected:
            raise ValidationError("At least one data source must be selected.")

        # Always start from a clean .input/ folder so stale snapshots cannot linger.
        clear_directory(input_dir)

        items: list[FetchItemResult] = []
        new_entries: list[SourceMetadata] = []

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
            else:
                meta, indicators = self._ine_api.fetch_table(
                    input_dir,
                    table_id=ine_table_id,
                    window_years=window_years,
                )
            new_entries.append(meta)
            items.append(_result_from_pair(meta, indicators))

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
                    discovered_urls = self._sepe.discover_official_ae_csv_urls(
                        window_years=window_years
                    )
                    if discovered_urls:
                        sepe_pairs = self._sepe.fetch_from_urls(
                            input_dir,
                            discovered_urls,
                            window_years=window_years,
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
                self._eurostat.fetch_it_sector_employment(input_dir, window_years=window_years),
            ):
                new_entries.append(meta)
                items.append(_result_from_pair(meta, indicators))

        manifest: ProvenanceManifest | None = None
        manifest_path: Path | None = None
        if new_entries:
            manager = ManifestManager(input_dir)
            manifest = manager.save_entries(new_entries)
            manifest_path = manager.manifest_path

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
