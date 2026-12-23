"""Non-destructive curation pipeline producing .curated/ JSON and CSV artifacts."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from src.curation.metrics import (
    AnnualSeriesSummary,
    Eu27RankingResult,
    MonthlyEvolutionSummary,
    QuarterlyEvolutionSummary,
    compute_annual_series_summary,
    compute_eu27_ranking,
    compute_quarterly_evolution,
    compute_sepe_monthly_evolution,
)
from src.domain.exceptions import CurationError, IngestionError, ValidationError
from src.domain.models import MarketIndicator, ProvenanceManifest, TimeSeriesPoint
from src.domain.sources import (
    EU27_AGGREGATE_CODE,
    SPAIN_GEO_CODE,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
)
from src.ingestion.doctor import parse_snapshot_indicators
from src.ingestion.manifest import ManifestManager


@dataclass(frozen=True)
class CuratedDataset:
    """Curated, provenance-linked dataset enforcing strict ISCO vs. NACE separation."""

    manifest: ProvenanceManifest
    ict_specialists_indicators: tuple[MarketIndicator, ...]
    it_sector_indicators: tuple[MarketIndicator, ...]
    ict_share_spain: AnnualSeriesSummary | None
    ict_share_eu27: AnnualSeriesSummary | None
    ict_share_ranking: Eu27RankingResult | None
    ict_volume_spain: AnnualSeriesSummary | None
    ict_volume_eu27: AnnualSeriesSummary | None
    sector_eurostat_spain: AnnualSeriesSummary | None
    sector_eurostat_eu27: AnnualSeriesSummary | None
    sector_eurostat_ranking: Eu27RankingResult | None
    sector_ine_quarterly: QuarterlyEvolutionSummary | None
    sepe_cno_summaries: tuple[MonthlyEvolutionSummary, ...]
    sepe_cnae_summaries: tuple[MonthlyEvolutionSummary, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize curated summary metrics with full provenance metadata."""
        return {
            "manifest": self.manifest.to_dict(),
            "ict_specialists_isco": {
                "share_spain": self.ict_share_spain.to_dict() if self.ict_share_spain else None,
                "share_eu27": self.ict_share_eu27.to_dict() if self.ict_share_eu27 else None,
                "share_ranking": (
                    self.ict_share_ranking.to_dict() if self.ict_share_ranking else None
                ),
                "volume_spain": self.ict_volume_spain.to_dict() if self.ict_volume_spain else None,
                "volume_eu27": self.ict_volume_eu27.to_dict() if self.ict_volume_eu27 else None,
                "sepe_cno_monthly": [s.to_dict() for s in self.sepe_cno_summaries],
            },
            "it_sector_nace_j62": {
                "ine_epa_quarterly": (
                    self.sector_ine_quarterly.to_dict() if self.sector_ine_quarterly else None
                ),
                "eurostat_spain": (
                    self.sector_eurostat_spain.to_dict() if self.sector_eurostat_spain else None
                ),
                "eurostat_eu27": (
                    self.sector_eurostat_eu27.to_dict() if self.sector_eurostat_eu27 else None
                ),
                "eurostat_ranking": (
                    self.sector_eurostat_ranking.to_dict() if self.sector_eurostat_ranking else None
                ),
                "sepe_cnae_monthly": [s.to_dict() for s in self.sepe_cnae_summaries],
            },
        }


def _export_indicators_csv(path: Path, indicators: tuple[MarketIndicator, ...]) -> None:
    """Export flattened observations for a single taxonomy scope with provenance columns."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "source",
                "dataset_id",
                "indicator_id",
                "taxonomy",
                "geo",
                "period",
                "year",
                "subperiod",
                "frequency",
                "value",
                "unit",
                "status",
                "sha256",
                "official_url",
            ]
        )
        for ind in indicators:
            for pt in ind.points:
                writer.writerow(
                    [
                        ind.source.source.value,
                        ind.source.dataset_id,
                        ind.indicator_id,
                        pt.taxonomy.value,
                        pt.geo,
                        pt.period,
                        pt.year,
                        "" if pt.subperiod is None else pt.subperiod,
                        pt.frequency.value,
                        "" if pt.value is None else pt.value,
                        pt.unit,
                        pt.status.value,
                        ind.source.sha256,
                        ind.source.official_url,
                    ]
                )


def _aggregate_sepe_monthly(
    indicators: tuple[MarketIndicator, ...],
    *,
    taxonomy: TaxonomyScope,
    id_prefix: str,
) -> tuple[MonthlyEvolutionSummary, ...]:
    """Merge monthly points across multiple SEPE snapshots sharing the same metric key."""
    grouped: dict[str, dict[tuple[int, int], float]] = defaultdict(lambda: defaultdict(float))
    units: dict[str, str] = {}

    for ind in indicators:
        if ind.source.source is not DataSource.SEPE:
            continue
        if ind.indicator_id.endswith("_paro_registrado"):
            metric_key = "paro_registrado"
        elif ind.indicator_id.endswith("_contratos_registrados"):
            metric_key = "contratos_registrados"
        else:
            metric_key = ind.indicator_id
        units[metric_key] = ind.unit
        for pt in ind.points:
            if pt.subperiod is None or pt.value is None:
                continue
            grouped[metric_key][(pt.year, pt.subperiod)] += pt.value

    summaries: list[MonthlyEvolutionSummary] = []
    for metric_key in ("paro_registrado", "contratos_registrados", *sorted(grouped)):
        if metric_key not in grouped or any(
            s.indicator_id == f"{id_prefix}_{metric_key}" for s in summaries
        ):
            continue
        ym_map = grouped[metric_key]
        months_per_year: dict[int, set[int]] = defaultdict(set)
        for year, month in ym_map:
            months_per_year[year].add(month)
        points = tuple(
            TimeSeriesPoint(
                period=f"{year:04d}-{month:02d}",
                year=year,
                subperiod=month,
                frequency=PeriodFrequency.MONTHLY,
                geo=SPAIN_GEO_CODE,
                value=round(ym_map[(year, month)], 2),
                unit=units[metric_key],
                status=(
                    PeriodStatus.INCOMPLETE
                    if len(months_per_year[year]) < 12
                    else PeriodStatus.FINAL
                ),
                taxonomy=taxonomy,
            )
            for year, month in sorted(ym_map)
        )
        summaries.append(compute_sepe_monthly_evolution(f"{id_prefix}_{metric_key}", points))
    return tuple(summaries)


class MarketCurator:
    """Verifies raw snapshots in .input/ and produces auditable outputs in .curated/."""

    def __init__(self, window_years: int = 5) -> None:
        self.window_years = max(1, window_years)

    def curate(self, input_dir: Path, curated_dir: Path) -> CuratedDataset:
        """Load verified snapshots, compute metrics, and write .curated/ artifacts."""
        manager = ManifestManager(input_dir)
        try:
            manifest = manager.load()
            errors = manager.verify()
        except ValidationError as exc:
            raise CurationError(f"Cannot curate data: {exc}") from exc
        if errors:
            raise CurationError("Raw snapshot verification failed: " + "; ".join(errors))

        ict_indicators: list[MarketIndicator] = []
        sector_indicators: list[MarketIndicator] = []

        for entry in manifest.entries:
            raw_bytes = (input_dir / entry.local_path).read_bytes()
            try:
                parsed = parse_snapshot_indicators(
                    entry,
                    raw_bytes,
                    window_years=self.window_years,
                )
            except (IngestionError, ValidationError, json.JSONDecodeError) as exc:
                raise CurationError(
                    f"Failed parsing snapshot '{entry.source.value}:{entry.dataset_id}': {exc}"
                ) from exc
            for ind in parsed:
                if ind.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO:
                    ict_indicators.append(ind)
                else:
                    sector_indicators.append(ind)

        ict_tuple = tuple(ict_indicators)
        sector_tuple = tuple(sector_indicators)

        ict_share_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.EUROSTAT and ind.unit == "PC_EMP"
            ),
            None,
        )
        ict_vol_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.EUROSTAT and ind.unit == "THS"
            ),
            None,
        )
        sector_euro_ind = next(
            (ind for ind in sector_tuple if ind.source.source is DataSource.EUROSTAT),
            None,
        )
        sector_ine_ind = (
            next(
                (
                    ind
                    for ind in sector_tuple
                    if ind.source.source is DataSource.INE
                    and ind.unit == "THS_PER"
                    and "_secj_" in ind.indicator_id
                ),
                None,
            )
            or next(
                (
                    ind
                    for ind in sector_tuple
                    if ind.source.source is DataSource.INE and ind.unit == "THS_PER"
                ),
                None,
            )
            or next((ind for ind in sector_tuple if ind.source.source is DataSource.INE), None)
        )

        sepe_cno = _aggregate_sepe_monthly(
            ict_tuple,
            taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
            id_prefix="sepe_cno11",
        )
        sepe_cnae = _aggregate_sepe_monthly(
            sector_tuple,
            taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
            id_prefix="sepe_cnae09",
        )

        dataset = CuratedDataset(
            manifest=manifest,
            ict_specialists_indicators=ict_tuple,
            it_sector_indicators=sector_tuple,
            ict_share_spain=(
                compute_annual_series_summary(ict_share_ind.points, SPAIN_GEO_CODE)
                if ict_share_ind
                else None
            ),
            ict_share_eu27=(
                compute_annual_series_summary(ict_share_ind.points, EU27_AGGREGATE_CODE)
                if ict_share_ind
                else None
            ),
            ict_share_ranking=(
                compute_eu27_ranking(ict_share_ind.points) if ict_share_ind else None
            ),
            ict_volume_spain=(
                compute_annual_series_summary(ict_vol_ind.points, SPAIN_GEO_CODE)
                if ict_vol_ind
                else None
            ),
            ict_volume_eu27=(
                compute_annual_series_summary(ict_vol_ind.points, EU27_AGGREGATE_CODE)
                if ict_vol_ind
                else None
            ),
            sector_eurostat_spain=(
                compute_annual_series_summary(sector_euro_ind.points, SPAIN_GEO_CODE)
                if sector_euro_ind
                else None
            ),
            sector_eurostat_eu27=(
                compute_annual_series_summary(sector_euro_ind.points, EU27_AGGREGATE_CODE)
                if sector_euro_ind
                else None
            ),
            sector_eurostat_ranking=(
                compute_eu27_ranking(sector_euro_ind.points) if sector_euro_ind else None
            ),
            sector_ine_quarterly=(
                compute_quarterly_evolution(sector_ine_ind.points) if sector_ine_ind else None
            ),
            sepe_cno_summaries=sepe_cno,
            sepe_cnae_summaries=sepe_cnae,
        )

        curated_dir.mkdir(parents=True, exist_ok=True)
        (curated_dir / "curated_dataset.json").write_text(
            json.dumps(dataset.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        _export_indicators_csv(curated_dir / "ict_specialists_isco.csv", ict_tuple)
        _export_indicators_csv(curated_dir / "it_sector_nace_j62.csv", sector_tuple)
        return dataset
