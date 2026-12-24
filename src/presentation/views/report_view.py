"""80-column, NO_COLOR-safe Rich console summary report for Spanish IT Market (sim)."""

from __future__ import annotations

from rich import box
from rich.panel import Panel
from rich.table import Table

from src.curation.curator import CuratedDataset
from src.curation.metrics import SepeAnnualSnapshotSummary
from src.domain.models import TimeSeriesPoint
from src.domain.sources import PeriodStatus
from src.i18n import t
from src.presentation.console import get_console, is_plain_mode
from src.presentation.views.common import (
    format_number as _fmt_num,
)
from src.presentation.views.common import (
    format_period_status_marker,
)
from src.presentation.views.common import (
    format_signed as _fmt_signed,
)


def _mark_status(text: str, status: PeriodStatus | None, lang: str) -> str:
    marker, _ = format_period_status_marker(status, lang=lang)
    return f"{text}{marker}"


def _render_breakdown_table(
    *,
    title: str,
    total_points: tuple[TimeSeriesPoint, ...],
    cno27_points: tuple[TimeSeriesPoint, ...],
    cno38_points: tuple[TimeSeriesPoint, ...],
    decimals: int,
    suffix: str,
    lang: str,
    box_style: box.Box,
    limit: int | None = None,
) -> None:
    """Render an 80-column CNO-11 27 / 38 / Total breakdown table."""
    map_27 = {p.period: p for p in cno27_points}
    map_38 = {p.period: p for p in cno38_points}
    rows = total_points[-limit:] if limit is not None else total_points

    table = Table(title=title, box=box_style, width=80)
    table.add_column(t("report.col_period", lang), style="code", no_wrap=True, width=10)
    table.add_column(t("report.col_cno27", lang), justify="right", no_wrap=True, width=12)
    table.add_column(t("report.col_cno38", lang), justify="right", no_wrap=True, width=12)
    table.add_column(t("report.col_total", lang), justify="right", no_wrap=True, width=12)
    table.add_column(t("report.col_status", lang), no_wrap=True, width=13)
    for pt in rows:
        p27 = map_27.get(pt.period)
        p38 = map_38.get(pt.period)
        _, status_label = format_period_status_marker(pt.status, lang=lang)
        table.add_row(
            pt.period,
            _fmt_num(p27.value, decimals, suffix) if p27 else "—",
            _fmt_num(p38.value, decimals, suffix) if p38 else "—",
            _mark_status(_fmt_num(pt.value, decimals, suffix), pt.status, lang),
            status_label,
        )
    get_console().print(table)


def _format_sepe_kpi_line(
    label: str,
    summary: SepeAnnualSnapshotSummary,
    lang: str,
) -> str:
    sepe_val = _mark_status(_fmt_num(summary.latest_value, 0), summary.latest_status, lang)
    yoy_part = (
        f" · YoY {summary.latest_final_year}: {_fmt_signed(summary.yoy_pct, 1, '%')}"
        if summary.yoy_pct is not None and summary.latest_final_year is not None
        else ""
    )
    return f"{label}: [primary]{sepe_val}[/primary] ({summary.latest_period or '—'}){yoy_part}"


def render_console_report(curated: CuratedDataset, *, lang: str = "en") -> None:
    """Render an 80-column executive IT labour-market summary in EN or ES."""
    con = get_console()
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED

    ict_es = curated.ict_share_spain
    ict_rank = curated.ict_share_ranking
    ine_ict = curated.ine_ict_quarterly
    ine_sec = curated.sector_ine_quarterly
    active_ine = ine_ict if ine_ict is not None else ine_sec
    ine_kpi_key = "report.kpi_ine_ict" if ine_ict is not None else "report.kpi_ine_sector"

    es_share_txt = (
        _mark_status(_fmt_num(ict_es.latest_value, 1, "%"), ict_es.latest_status, lang)
        if ict_es
        else "—"
    )
    es_share_yr = f" ({ict_es.end_year})" if ict_es and ict_es.end_year else ""
    gap_txt = _fmt_signed(ict_rank.spain_minus_eu27, 2, " pp") if ict_rank else "—"
    rank_txt = (
        f"#{ict_rank.spain_rank}/{ict_rank.total_countries}"
        if ict_rank and ict_rank.spain_rank
        else "—"
    )
    ine_txt = (
        _mark_status(_fmt_num(active_ine.latest_value, 1, "k"), active_ine.latest_status, lang)
        if active_ine
        else "—"
    )
    ine_period = f" ({active_ine.latest_period})" if active_ine and active_ine.latest_period else ""

    kpi_lines = [
        f"{t('report.kpi_es_ict', lang)}: [primary]{es_share_txt}[/primary]{es_share_yr}",
        f"{t('report.kpi_eu_gap', lang)}: [accent]{gap_txt}[/accent]   "
        f"{t('report.kpi_eu_rank', lang)}: [primary]{rank_txt}[/primary]",
        f"{t(ine_kpi_key, lang)}: [primary]{ine_txt}[/primary]{ine_period}",
    ]
    if curated.ict_female_share_spain is not None:
        fs = curated.ict_female_share_spain
        fr = curated.ict_female_share_ranking
        fs_txt = _mark_status(_fmt_num(fs.latest_value, 1, "%"), fs.latest_status, lang)
        fgap = _fmt_signed(fr.spain_minus_eu27, 2, " pp") if fr else "—"
        frank = f"#{fr.spain_rank}/{fr.total_countries}" if fr and fr.spain_rank else "—"
        kpi_lines.append(
            f"{t('report.kpi_women_ict', lang)}: [primary]{fs_txt}[/primary] "
            f"({fgap} EU-27, {frank})"
        )
    if curated.sector_labour_cost_spain is not None:
        lc = curated.sector_labour_cost_spain
        lr = curated.sector_labour_cost_ranking
        lc_txt = _mark_status(_fmt_num(lc.latest_value, 1, " €/h"), lc.latest_status, lang)
        lgap = _fmt_signed(lr.spain_minus_eu27, 1, " €/h") if lr else "—"
        lrank = f"#{lr.spain_rank}/{lr.total_countries}" if lr and lr.spain_rank else "—"
        kpi_lines.append(
            f"{t('report.kpi_sector_cost', lang)}: [primary]{lc_txt}[/primary] "
            f"({lgap} EU-27, {lrank})"
        )
    if curated.sepe_cno_unemployment is not None:
        kpi_lines.append(
            _format_sepe_kpi_line(
                t("report.kpi_sepe_cno_unemp", lang),
                curated.sepe_cno_unemployment,
                lang,
            )
        )
    if curated.sepe_cno_contracts is not None:
        kpi_lines.append(
            _format_sepe_kpi_line(
                t("report.kpi_sepe_cno_contracts", lang),
                curated.sepe_cno_contracts,
                lang,
            )
        )
    for summary in curated.sepe_cno_summaries:
        label = (
            t("report.kpi_sepe_cno", lang)
            if "paro" in summary.indicator_id
            else f"SEPE CNO ({summary.unit})"
        )
        sepe_val = _mark_status(_fmt_num(summary.latest_value, 0), summary.latest_status, lang)
        kpi_lines.append(f"{label}: [primary]{sepe_val}[/primary] ({summary.latest_period or '—'})")
    for summary in curated.sepe_cnae_summaries:
        label = (
            t("report.kpi_sepe_cnae", lang)
            if "paro" in summary.indicator_id
            else f"SEPE CNAE 62-63 ({summary.unit})"
        )
        sepe_cval = _mark_status(_fmt_num(summary.latest_value, 0), summary.latest_status, lang)
        kpi_lines.append(
            f"{label}: [primary]{sepe_cval}[/primary] ({summary.latest_period or '—'})"
        )

    con.print(
        Panel(
            "\n".join(kpi_lines),
            title=t("report.kpi_title", lang),
            box=box_style,
            width=80,
        )
    )

    if ict_rank and ict_rank.benchmarks:
        table = Table(
            title=t("report.bench_title", lang, year=ict_rank.year or "—"),
            box=box_style,
            width=80,
        )
        table.add_column(t("report.col_geo", lang), style="code", no_wrap=True, width=10)
        table.add_column(t("report.col_value", lang), justify="right", no_wrap=True, width=10)
        table.add_column(t("report.col_gap_es", lang), justify="right", no_wrap=True, width=10)
        table.add_column(t("report.col_gap_eu", lang), justify="right", no_wrap=True, width=10)
        table.add_column(t("report.col_rank", lang), justify="right", no_wrap=True, width=8)
        table.add_column(t("report.col_flag", lang), no_wrap=True, width=12)

        for row in ict_rank.benchmarks:
            rank_cell = f"#{row.rank}" if row.rank is not None else "—"
            _, flag_cell = format_period_status_marker(row.status, lang=lang)
            table.add_row(
                row.geo,
                _mark_status(_fmt_num(row.value, 1, "%"), row.status, lang),
                _fmt_signed(row.gap_vs_spain, 1, ""),
                _fmt_signed(row.gap_vs_eu27, 1, ""),
                rank_cell,
                flag_cell,
            )
        con.print(table)

    if ine_ict and ine_ict.points:
        _render_breakdown_table(
            title=t("report.ine_ict_title", lang),
            total_points=ine_ict.points,
            cno27_points=curated.ine_ict_cno27_quarterly.points
            if curated.ine_ict_cno27_quarterly
            else (),
            cno38_points=curated.ine_ict_cno38_quarterly.points
            if curated.ine_ict_cno38_quarterly
            else (),
            decimals=1,
            suffix="k",
            lang=lang,
            box_style=box_style,
            limit=8,
        )
    elif ine_sec and ine_sec.points:
        itable = Table(title=t("report.ine_title", lang), box=box_style, width=80)
        itable.add_column(t("report.col_period", lang), style="code", no_wrap=True, width=10)
        itable.add_column(t("report.col_value", lang), justify="right", no_wrap=True, width=14)
        itable.add_column(t("report.col_unit", lang), no_wrap=True, width=10)
        itable.add_column(t("report.col_status", lang), no_wrap=True, width=14)
        for pt in ine_sec.points[-8:]:
            _, status_label = format_period_status_marker(pt.status, lang=lang)
            itable.add_row(
                pt.period,
                _mark_status(_fmt_num(pt.value, 1), pt.status, lang),
                pt.unit,
                status_label,
            )
        con.print(itable)

    if curated.sepe_cno_unemployment and curated.sepe_cno_unemployment.points:
        _render_breakdown_table(
            title=t("report.sepe_ict_unemp_title", lang),
            total_points=curated.sepe_cno_unemployment.points,
            cno27_points=curated.sepe_cno_unemployment.cno27_points,
            cno38_points=curated.sepe_cno_unemployment.cno38_points,
            decimals=0,
            suffix="",
            lang=lang,
            box_style=box_style,
        )

    if curated.sepe_cno_contracts and curated.sepe_cno_contracts.points:
        _render_breakdown_table(
            title=t("report.sepe_ict_contracts_title", lang),
            total_points=curated.sepe_cno_contracts.points,
            cno27_points=curated.sepe_cno_contracts.cno27_points,
            cno38_points=curated.sepe_cno_contracts.cno38_points,
            decimals=0,
            suffix="",
            lang=lang,
            box_style=box_style,
        )

    if (
        (ine_ict and ine_ict.points)
        or (curated.sepe_cno_unemployment and curated.sepe_cno_unemployment.points)
        or (curated.sepe_cno_contracts and curated.sepe_cno_contracts.points)
    ):
        con.print(f"[muted]{t('report.cno27_legend', lang)}[/muted]")
        con.print(f"[muted]{t('report.cno38_legend', lang)}[/muted]")

    con.print(f"[muted]* {t('report.footnote_partial', lang)}[/muted]")
