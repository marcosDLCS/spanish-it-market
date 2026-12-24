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
    SepeAnnualSnapshotSummary,
    compute_annual_series_summary,
    compute_eu27_ranking,
    compute_quarterly_evolution,
    compute_sepe_annual_snapshot_summary,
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
    ine_ict_quarterly: QuarterlyEvolutionSummary | None = None
    ine_ict_cno27_quarterly: QuarterlyEvolutionSummary | None = None
    ine_ict_cno38_quarterly: QuarterlyEvolutionSummary | None = None
    sepe_cno_unemployment: SepeAnnualSnapshotSummary | None = None
    sepe_cno_contracts: SepeAnnualSnapshotSummary | None = None
    ict_female_share_spain: AnnualSeriesSummary | None = None
    ict_female_share_eu27: AnnualSeriesSummary | None = None
    ict_female_share_ranking: Eu27RankingResult | None = None
    ine_ict_female_share_quarterly: QuarterlyEvolutionSummary | None = None
    sector_labour_cost_spain: AnnualSeriesSummary | None = None
    sector_labour_cost_eu27: AnnualSeriesSummary | None = None
    sector_labour_cost_ranking: Eu27RankingResult | None = None
    sector_wage_spain: AnnualSeriesSummary | None = None
    sector_ine_etcl_total: QuarterlyEvolutionSummary | None = None
    sector_ine_etcl_wage: QuarterlyEvolutionSummary | None = None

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
                "female_share_spain": (
                    self.ict_female_share_spain.to_dict() if self.ict_female_share_spain else None
                ),
                "female_share_eu27": (
                    self.ict_female_share_eu27.to_dict() if self.ict_female_share_eu27 else None
                ),
                "female_share_ranking": (
                    self.ict_female_share_ranking.to_dict()
                    if self.ict_female_share_ranking
                    else None
                ),
                "ine_epa_quarterly": (
                    self.ine_ict_quarterly.to_dict() if self.ine_ict_quarterly else None
                ),
                "ine_epa_cno27_quarterly": (
                    self.ine_ict_cno27_quarterly.to_dict() if self.ine_ict_cno27_quarterly else None
                ),
                "ine_epa_cno38_quarterly": (
                    self.ine_ict_cno38_quarterly.to_dict() if self.ine_ict_cno38_quarterly else None
                ),
                "ine_epa_female_share_quarterly": (
                    self.ine_ict_female_share_quarterly.to_dict()
                    if self.ine_ict_female_share_quarterly
                    else None
                ),
                "sepe_cno_unemployment": (
                    self.sepe_cno_unemployment.to_dict() if self.sepe_cno_unemployment else None
                ),
                "sepe_cno_contracts": (
                    self.sepe_cno_contracts.to_dict() if self.sepe_cno_contracts else None
                ),
                "sepe_cno_monthly": [s.to_dict() for s in self.sepe_cno_summaries],
            },
            "it_sector_nace_j62": {
                "ine_epa_quarterly": (
                    self.sector_ine_quarterly.to_dict() if self.sector_ine_quarterly else None
                ),
                "ine_etcl_total_eur_hr": (
                    self.sector_ine_etcl_total.to_dict() if self.sector_ine_etcl_total else None
                ),
                "ine_etcl_wage_eur_hr": (
                    self.sector_ine_etcl_wage.to_dict() if self.sector_ine_etcl_wage else None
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
                "labour_cost_spain": (
                    self.sector_labour_cost_spain.to_dict()
                    if self.sector_labour_cost_spain
                    else None
                ),
                "labour_cost_eu27": (
                    self.sector_labour_cost_eu27.to_dict() if self.sector_labour_cost_eu27 else None
                ),
                "labour_cost_ranking": (
                    self.sector_labour_cost_ranking.to_dict()
                    if self.sector_labour_cost_ranking
                    else None
                ),
                "wage_spain": (
                    self.sector_wage_spain.to_dict() if self.sector_wage_spain else None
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


def _is_sepe_occupation_xls_indicator(ind: MarketIndicator) -> bool:
    """Return True for indicators parsed from official SEPE .xls occupation workbooks."""
    return ind.source.source is DataSource.SEPE and ind.source.local_path.lower().endswith(".xls")


def _aggregate_sepe_xls_snapshots(
    indicators: tuple[MarketIndicator, ...],
    *,
    metric_key: str,
    summary_id: str,
) -> SepeAnnualSnapshotSummary | None:
    """Collect 5-year SEPE .xls occupation points (total, CNO 27, CNO 38) for one metric."""
    total_pts: list[TimeSeriesPoint] = []
    cno27_pts: list[TimeSeriesPoint] = []
    cno38_pts: list[TimeSeriesPoint] = []
    for ind in indicators:
        if not _is_sepe_occupation_xls_indicator(ind):
            continue
        if ind.indicator_id.endswith(f"_{metric_key}"):
            total_pts.extend(ind.points)
        elif ind.indicator_id.endswith(f"_{metric_key}_cno27"):
            cno27_pts.extend(ind.points)
        elif ind.indicator_id.endswith(f"_{metric_key}_cno38"):
            cno38_pts.extend(ind.points)
    if not total_pts and not cno27_pts and not cno38_pts:
        return None
    return compute_sepe_annual_snapshot_summary(
        summary_id,
        total_pts,
        cno27_points=cno27_pts,
        cno38_points=cno38_pts,
    )


def _aggregate_sepe_monthly(
    indicators: tuple[MarketIndicator, ...],
    *,
    taxonomy: TaxonomyScope,
    id_prefix: str,
) -> tuple[MonthlyEvolutionSummary, ...]:
    """Merge monthly points across multiple SEPE CSV/XLSX snapshots sharing the same metric key."""
    grouped: dict[str, dict[tuple[int, int], float]] = defaultdict(lambda: defaultdict(float))
    units: dict[str, str] = {}

    for ind in indicators:
        if ind.source.source is not DataSource.SEPE or _is_sepe_occupation_xls_indicator(ind):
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
                if ind.source.source is DataSource.EUROSTAT
                and ind.source.dataset_id == "isoc_sks_itspt"
                and ind.unit == "PC_EMP"
            ),
            None,
        )
        ict_vol_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.EUROSTAT
                and ind.source.dataset_id == "isoc_sks_itspt"
                and ind.unit == "THS"
            ),
            None,
        )
        ict_female_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.EUROSTAT
                and ind.indicator_id == "eurostat_isoc_sks_itsps_f_pc"
            ),
            None,
        )
        sector_euro_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.EUROSTAT
                and ind.source.dataset_id == "lfsa_egan2"
            ),
            None,
        )
        sector_ine_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.INE
                and ind.unit == "THS_PER"
                and "_secj_" in ind.indicator_id
            ),
            None,
        ) or next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.INE and ind.unit == "THS_PER"
            ),
            None,
        )
        sector_lc_total_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.EUROSTAT
                and ind.indicator_id == "eurostat_lc_lci_lev_d1_d4_md5_eur"
            ),
            None,
        )
        sector_lc_wage_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.EUROSTAT
                and ind.indicator_id == "eurostat_lc_lci_lev_d11_eur"
            ),
            None,
        )
        sector_etcl_total_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.INE
                and ind.indicator_id.endswith("_secj_total_eur_hr")
            ),
            None,
        )
        sector_etcl_wage_ind = next(
            (
                ind
                for ind in sector_tuple
                if ind.source.source is DataSource.INE
                and ind.indicator_id.endswith("_secj_wage_eur_hr")
            ),
            None,
        )

        ict_ine_total_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.INE
                and ind.unit == "THS_PER"
                and "_ict_total_" in ind.indicator_id
            ),
            None,
        )
        ict_ine_cno27_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.INE
                and ind.unit == "THS_PER"
                and "_cno27_" in ind.indicator_id
                and "_male_" not in ind.indicator_id
                and "_female_" not in ind.indicator_id
            ),
            None,
        )
        ict_ine_cno38_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.INE
                and ind.unit == "THS_PER"
                and "_cno38_" in ind.indicator_id
                and "_male_" not in ind.indicator_id
                and "_female_" not in ind.indicator_id
            ),
            None,
        )
        ict_ine_female_share_ind = next(
            (
                ind
                for ind in ict_tuple
                if ind.source.source is DataSource.INE
                and "_ict_female_share_pct" in ind.indicator_id
            ),
            None,
        )

        sepe_cno_unemp = _aggregate_sepe_xls_snapshots(
            ict_tuple,
            metric_key="paro_registrado",
            summary_id="sepe_cno11_paro_registrado_5y",
        )
        sepe_cno_contracts = _aggregate_sepe_xls_snapshots(
            ict_tuple,
            metric_key="contratos_registrados",
            summary_id="sepe_cno11_contratos_registrados_5y",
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
            ine_ict_quarterly=(
                compute_quarterly_evolution(ict_ine_total_ind.points) if ict_ine_total_ind else None
            ),
            ine_ict_cno27_quarterly=(
                compute_quarterly_evolution(ict_ine_cno27_ind.points) if ict_ine_cno27_ind else None
            ),
            ine_ict_cno38_quarterly=(
                compute_quarterly_evolution(ict_ine_cno38_ind.points) if ict_ine_cno38_ind else None
            ),
            sepe_cno_unemployment=sepe_cno_unemp,
            sepe_cno_contracts=sepe_cno_contracts,
            ict_female_share_spain=(
                compute_annual_series_summary(ict_female_ind.points, SPAIN_GEO_CODE)
                if ict_female_ind
                else None
            ),
            ict_female_share_eu27=(
                compute_annual_series_summary(ict_female_ind.points, EU27_AGGREGATE_CODE)
                if ict_female_ind
                else None
            ),
            ict_female_share_ranking=(
                compute_eu27_ranking(ict_female_ind.points) if ict_female_ind else None
            ),
            ine_ict_female_share_quarterly=(
                compute_quarterly_evolution(ict_ine_female_share_ind.points)
                if ict_ine_female_share_ind
                else None
            ),
            sector_labour_cost_spain=(
                compute_annual_series_summary(sector_lc_total_ind.points, SPAIN_GEO_CODE)
                if sector_lc_total_ind
                else None
            ),
            sector_labour_cost_eu27=(
                compute_annual_series_summary(sector_lc_total_ind.points, EU27_AGGREGATE_CODE)
                if sector_lc_total_ind
                else None
            ),
            sector_labour_cost_ranking=(
                compute_eu27_ranking(sector_lc_total_ind.points) if sector_lc_total_ind else None
            ),
            sector_wage_spain=(
                compute_annual_series_summary(sector_lc_wage_ind.points, SPAIN_GEO_CODE)
                if sector_lc_wage_ind
                else None
            ),
            sector_ine_etcl_total=(
                compute_quarterly_evolution(sector_etcl_total_ind.points)
                if sector_etcl_total_ind
                else None
            ),
            sector_ine_etcl_wage=(
                compute_quarterly_evolution(sector_etcl_wage_ind.points)
                if sector_etcl_wage_ind
                else None
            ),
        )

        curated_dir.mkdir(parents=True, exist_ok=True)
        (curated_dir / "curated_dataset.json").write_text(
            json.dumps(dataset.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        _export_indicators_csv(curated_dir / "ict_specialists_isco.csv", ict_tuple)
        _export_indicators_csv(curated_dir / "it_sector_nace_j62.csv", sector_tuple)
        return dataset
