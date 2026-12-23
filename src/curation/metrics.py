"""Auditable labour-market evolution, YoY, CAGR, peer, and EU-27 ranking calculations."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from src.domain.models import TimeSeriesPoint
from src.domain.sources import (
    EU27_AGGREGATE_CODE,
    EU27_MEMBER_CODES,
    EUROPEAN_PEER_CODES,
    SPAIN_GEO_CODE,
    PeriodStatus,
)


def compute_yoy_pct(current: TimeSeriesPoint, previous: TimeSeriesPoint) -> float | None:
    """Compute YoY percentage delta strictly between complete FINAL observations."""
    if not current.is_complete_for_yoy or not previous.is_complete_for_yoy:
        return None
    assert current.value is not None and previous.value is not None
    if previous.value == 0:
        return None
    return round(((current.value - previous.value) / previous.value) * 100.0, 2)


def compute_cagr_pct(
    start_value: float | None,
    end_value: float | None,
    years: int,
) -> float | None:
    """Compute compound annual growth rate (%) across ``years`` positive intervals."""
    if start_value is None or end_value is None or years <= 0:
        return None
    if start_value <= 0 or end_value <= 0:
        return None
    return round((((end_value / start_value) ** (1.0 / years)) - 1.0) * 100.0, 2)


@dataclass(frozen=True)
class AnnualSeriesSummary:
    """Summary of an annual indicator for a single geography."""

    geo: str
    unit: str
    start_year: int | None
    end_year: int | None
    latest_value: float | None
    latest_status: PeriodStatus | None
    latest_final_year: int | None
    latest_final_value: float | None
    yoy_pct: float | None
    cagr_pct: float | None
    points: tuple[TimeSeriesPoint, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "geo": self.geo,
            "unit": self.unit,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "latest_value": self.latest_value,
            "latest_status": self.latest_status.value if self.latest_status else None,
            "latest_final_year": self.latest_final_year,
            "latest_final_value": self.latest_final_value,
            "yoy_pct": self.yoy_pct,
            "cagr_pct": self.cagr_pct,
            "point_count": len(self.points),
        }


@dataclass(frozen=True)
class PeerBenchmarkRow:
    """Single row comparing Spain, EU-27 aggregate, or a curated peer country."""

    geo: str
    year: int
    value: float | None
    status: PeriodStatus | None
    rank: int | None
    gap_vs_spain: float | None
    gap_vs_eu27: float | None

    def to_dict(self) -> dict[str, object]:
        return {
            "geo": self.geo,
            "year": self.year,
            "value": self.value,
            "status": self.status.value if self.status else None,
            "rank": self.rank,
            "gap_vs_spain": self.gap_vs_spain,
            "gap_vs_eu27": self.gap_vs_eu27,
        }


@dataclass(frozen=True)
class Eu27RankingResult:
    """Exact EU-27 ranking computed strictly across the 27 EU member states (excl. aggregate)."""

    year: int | None
    unit: str
    spain_rank: int | None
    total_countries: int
    spain_value: float | None
    spain_status: PeriodStatus | None
    eu27_value: float | None
    eu27_status: PeriodStatus | None
    spain_minus_eu27: float | None
    benchmarks: tuple[PeerBenchmarkRow, ...]
    full_ranking: tuple[tuple[int, str, float, PeriodStatus], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "year": self.year,
            "unit": self.unit,
            "spain_rank": self.spain_rank,
            "total_countries": self.total_countries,
            "spain_value": self.spain_value,
            "spain_status": self.spain_status.value if self.spain_status else None,
            "eu27_value": self.eu27_value,
            "eu27_status": self.eu27_status.value if self.eu27_status else None,
            "spain_minus_eu27": self.spain_minus_eu27,
            "benchmarks": [row.to_dict() for row in self.benchmarks],
            "full_ranking": [
                {"rank": r, "geo": g, "value": v, "status": s.value}
                for r, g, v, s in self.full_ranking
            ],
        }


@dataclass(frozen=True)
class QuarterlyEvolutionSummary:
    """Quarterly IT-sector evolution (e.g. INE EPA Section J)."""

    unit: str
    latest_period: str | None
    latest_value: float | None
    latest_status: PeriodStatus | None
    latest_yoy_pct: float | None
    points: tuple[TimeSeriesPoint, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "unit": self.unit,
            "latest_period": self.latest_period,
            "latest_value": self.latest_value,
            "latest_status": self.latest_status.value if self.latest_status else None,
            "latest_yoy_pct": self.latest_yoy_pct,
            "point_count": len(self.points),
        }


@dataclass(frozen=True)
class MonthlyEvolutionSummary:
    """Monthly SEPE evolution summarizing complete annual totals separately from partial years."""

    indicator_id: str
    unit: str
    latest_period: str | None
    latest_value: float | None
    latest_status: PeriodStatus | None
    complete_annual_totals: tuple[tuple[int, float], ...]
    incomplete_years: tuple[int, ...]
    points: tuple[TimeSeriesPoint, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "indicator_id": self.indicator_id,
            "unit": self.unit,
            "latest_period": self.latest_period,
            "latest_value": self.latest_value,
            "latest_status": self.latest_status.value if self.latest_status else None,
            "complete_annual_totals": [
                {"year": y, "total": t} for y, t in self.complete_annual_totals
            ],
            "incomplete_years": list(self.incomplete_years),
            "point_count": len(self.points),
        }


@dataclass(frozen=True)
class SepeAnnualSnapshotSummary:
    """5-year SEPE CNO-11 ICT occupation snapshot series separating FINAL vs. incomplete YTD."""

    indicator_id: str
    unit: str
    latest_period: str | None
    latest_value: float | None
    latest_status: PeriodStatus | None
    latest_final_year: int | None
    latest_final_value: float | None
    yoy_pct: float | None
    cagr_pct: float | None
    points: tuple[TimeSeriesPoint, ...]
    cno27_points: tuple[TimeSeriesPoint, ...] = ()
    cno38_points: tuple[TimeSeriesPoint, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "indicator_id": self.indicator_id,
            "unit": self.unit,
            "latest_period": self.latest_period,
            "latest_value": self.latest_value,
            "latest_status": self.latest_status.value if self.latest_status else None,
            "latest_final_year": self.latest_final_year,
            "latest_final_value": self.latest_final_value,
            "yoy_pct": self.yoy_pct,
            "cagr_pct": self.cagr_pct,
            "point_count": len(self.points),
            "points": [
                {
                    "period": p.period,
                    "year": p.year,
                    "value": p.value,
                    "status": p.status.value,
                }
                for p in self.points
            ],
        }


def compute_sepe_annual_snapshot_summary(
    indicator_id: str,
    total_points: Sequence[TimeSeriesPoint],
    cno27_points: Sequence[TimeSeriesPoint] = (),
    cno38_points: Sequence[TimeSeriesPoint] = (),
) -> SepeAnnualSnapshotSummary:
    """Summarize 5-year SEPE December snapshots + incomplete YTD excluding partial from YoY/CAGR."""
    ordered = tuple(sorted(total_points, key=lambda p: (p.year, p.subperiod or 0)))
    ordered_27 = tuple(sorted(cno27_points, key=lambda p: (p.year, p.subperiod or 0)))
    ordered_38 = tuple(sorted(cno38_points, key=lambda p: (p.year, p.subperiod or 0)))
    if not ordered:
        return SepeAnnualSnapshotSummary(
            indicator_id=indicator_id,
            unit="",
            latest_period=None,
            latest_value=None,
            latest_status=None,
            latest_final_year=None,
            latest_final_value=None,
            yoy_pct=None,
            cagr_pct=None,
            points=(),
            cno27_points=ordered_27,
            cno38_points=ordered_38,
        )

    latest = ordered[-1]
    final_points = [p for p in ordered if p.is_complete_for_yoy]
    latest_final = final_points[-1] if final_points else None

    yoy_pct: float | None = None
    if latest_final is not None:
        prev_final = next((p for p in final_points if p.year == latest_final.year - 1), None)
        if prev_final is not None:
            yoy_pct = compute_yoy_pct(latest_final, prev_final)

    cagr_pct: float | None = None
    if len(final_points) >= 2:
        first_final = final_points[0]
        last_final = final_points[-1]
        span = last_final.year - first_final.year
        cagr_pct = compute_cagr_pct(first_final.value, last_final.value, span)

    return SepeAnnualSnapshotSummary(
        indicator_id=indicator_id,
        unit=latest.unit,
        latest_period=latest.period,
        latest_value=latest.value,
        latest_status=latest.status,
        latest_final_year=latest_final.year if latest_final else None,
        latest_final_value=latest_final.value if latest_final else None,
        yoy_pct=yoy_pct,
        cagr_pct=cagr_pct,
        points=ordered,
        cno27_points=ordered_27,
        cno38_points=ordered_38,
    )


def compute_annual_series_summary(
    points: Sequence[TimeSeriesPoint],
    geo: str,
) -> AnnualSeriesSummary:
    """Compute final-only YoY and CAGR summary for an annual time series of ``geo``."""
    scoped = tuple(sorted((p for p in points if p.geo == geo), key=lambda p: p.year))
    if not scoped:
        return AnnualSeriesSummary(
            geo=geo,
            unit="",
            start_year=None,
            end_year=None,
            latest_value=None,
            latest_status=None,
            latest_final_year=None,
            latest_final_value=None,
            yoy_pct=None,
            cagr_pct=None,
            points=(),
        )

    latest = scoped[-1]
    final_points = [p for p in scoped if p.is_complete_for_yoy]
    latest_final = final_points[-1] if final_points else None

    yoy_pct: float | None = None
    if latest_final is not None:
        prev_year = latest_final.year - 1
        prev_final = next((p for p in final_points if p.year == prev_year), None)
        if prev_final is not None:
            yoy_pct = compute_yoy_pct(latest_final, prev_final)

    cagr_pct: float | None = None
    if len(final_points) >= 2:
        first_final = final_points[0]
        last_final = final_points[-1]
        span = last_final.year - first_final.year
        cagr_pct = compute_cagr_pct(first_final.value, last_final.value, span)

    return AnnualSeriesSummary(
        geo=geo,
        unit=latest.unit,
        start_year=scoped[0].year,
        end_year=latest.year,
        latest_value=latest.value,
        latest_status=latest.status,
        latest_final_year=latest_final.year if latest_final else None,
        latest_final_value=latest_final.value if latest_final else None,
        yoy_pct=yoy_pct,
        cagr_pct=cagr_pct,
        points=scoped,
    )


def compute_eu27_ranking(
    points: Sequence[TimeSeriesPoint],
    target_year: int | None = None,
) -> Eu27RankingResult:
    """Rank Spain strictly among the 27 EU member states and tabulate peer benchmarks."""
    if not points:
        return Eu27RankingResult(
            year=target_year,
            unit="",
            spain_rank=None,
            total_countries=0,
            spain_value=None,
            spain_status=None,
            eu27_value=None,
            eu27_status=None,
            spain_minus_eu27=None,
            benchmarks=(),
            full_ranking=(),
        )

    unit = points[0].unit
    if target_year is None:
        # Prefer latest year where Spain has a numeric value.
        es_years = sorted(
            {p.year for p in points if p.geo == SPAIN_GEO_CODE and p.value is not None}
        )
        year = es_years[-1] if es_years else max(p.year for p in points)
    else:
        year = target_year

    by_geo = {p.geo: p for p in points if p.year == year}
    member_entries = [
        (geo, float(by_geo[geo].value), by_geo[geo].status)
        for geo in EU27_MEMBER_CODES
        if geo in by_geo and by_geo[geo].value is not None
    ]
    member_entries.sort(key=lambda item: (-item[1], item[0]))

    full_ranking: list[tuple[int, str, float, PeriodStatus]] = []
    rank_by_geo: dict[str, int] = {}
    for idx, (geo, val, status) in enumerate(member_entries, start=1):
        full_ranking.append((idx, geo, val, status))
        rank_by_geo[geo] = idx

    spain_pt = by_geo.get(SPAIN_GEO_CODE)
    eu27_pt = by_geo.get(EU27_AGGREGATE_CODE)
    spain_val = spain_pt.value if spain_pt else None
    eu27_val = eu27_pt.value if eu27_pt else None
    spain_minus_eu27 = (
        round(spain_val - eu27_val, 2) if spain_val is not None and eu27_val is not None else None
    )

    benchmark_order = (SPAIN_GEO_CODE, EU27_AGGREGATE_CODE, *EUROPEAN_PEER_CODES)
    benchmarks: list[PeerBenchmarkRow] = []
    for geo in benchmark_order:
        pt = by_geo.get(geo)
        val = pt.value if pt else None
        benchmarks.append(
            PeerBenchmarkRow(
                geo=geo,
                year=year,
                value=val,
                status=pt.status if pt else None,
                rank=rank_by_geo.get(geo),
                gap_vs_spain=(
                    round(val - spain_val, 2) if val is not None and spain_val is not None else None
                ),
                gap_vs_eu27=(
                    round(val - eu27_val, 2) if val is not None and eu27_val is not None else None
                ),
            )
        )

    return Eu27RankingResult(
        year=year,
        unit=unit,
        spain_rank=rank_by_geo.get(SPAIN_GEO_CODE),
        total_countries=len(member_entries),
        spain_value=spain_val,
        spain_status=spain_pt.status if spain_pt else None,
        eu27_value=eu27_val,
        eu27_status=eu27_pt.status if eu27_pt else None,
        spain_minus_eu27=spain_minus_eu27,
        benchmarks=tuple(benchmarks),
        full_ranking=tuple(full_ranking),
    )


def compute_quarterly_evolution(points: Sequence[TimeSeriesPoint]) -> QuarterlyEvolutionSummary:
    """Summarize quarterly series computing same-quarter YoY strictly on FINAL quarters."""
    ordered = tuple(sorted(points, key=lambda p: (p.year, p.subperiod or 0)))
    if not ordered:
        return QuarterlyEvolutionSummary(
            unit="",
            latest_period=None,
            latest_value=None,
            latest_status=None,
            latest_yoy_pct=None,
            points=(),
        )

    latest = ordered[-1]
    by_yq = {(p.year, p.subperiod): p for p in ordered}
    latest_yoy: float | None = None
    for pt in reversed(ordered):
        if not pt.is_complete_for_yoy:
            continue
        prev = by_yq.get((pt.year - 1, pt.subperiod))
        if prev is not None and prev.is_complete_for_yoy:
            latest_yoy = compute_yoy_pct(pt, prev)
            break

    return QuarterlyEvolutionSummary(
        unit=latest.unit,
        latest_period=latest.period,
        latest_value=latest.value,
        latest_status=latest.status,
        latest_yoy_pct=latest_yoy,
        points=ordered,
    )


def compute_sepe_monthly_evolution(
    indicator_id: str,
    points: Sequence[TimeSeriesPoint],
) -> MonthlyEvolutionSummary:
    """Summarize monthly SEPE data, separating complete 12-month years from partial years."""
    ordered = tuple(sorted(points, key=lambda p: (p.year, p.subperiod or 0)))
    if not ordered:
        return MonthlyEvolutionSummary(
            indicator_id=indicator_id,
            unit="",
            latest_period=None,
            latest_value=None,
            latest_status=None,
            complete_annual_totals=(),
            incomplete_years=(),
            points=(),
        )

    by_year: dict[int, list[TimeSeriesPoint]] = defaultdict(list)
    for pt in ordered:
        by_year[pt.year].append(pt)

    complete_totals: list[tuple[int, float]] = []
    incomplete_years: list[int] = []
    for year in sorted(by_year):
        year_pts = by_year[year]
        distinct_months = {p.subperiod for p in year_pts if p.subperiod is not None}
        all_final = all(p.is_complete_for_yoy for p in year_pts)
        if len(distinct_months) == 12 and all_final:
            complete_totals.append((year, round(sum(p.value or 0.0 for p in year_pts), 2)))
        else:
            incomplete_years.append(year)

    latest = ordered[-1]
    return MonthlyEvolutionSummary(
        indicator_id=indicator_id,
        unit=latest.unit,
        latest_period=latest.period,
        latest_value=latest.value,
        latest_status=latest.status,
        complete_annual_totals=tuple(complete_totals),
        incomplete_years=tuple(incomplete_years),
        points=ordered,
    )
