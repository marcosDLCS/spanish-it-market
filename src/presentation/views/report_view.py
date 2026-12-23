"""80-column, NO_COLOR-safe Rich console summary report for Spanish IT Market (sim)."""

from __future__ import annotations

from rich import box
from rich.panel import Panel
from rich.table import Table

from src.curation.curator import CuratedDataset
from src.domain.sources import PeriodStatus
from src.i18n import t
from src.presentation.console import get_console, is_plain_mode
from src.presentation.views.common import format_period_status_marker, render_provenance_table


def _fmt_num(val: float | None, decimals: int = 1, suffix: str = "") -> str:
    if val is None:
        return "—"
    return f"{val:,.{decimals}f}{suffix}"


def _fmt_signed(val: float | None, decimals: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{decimals}f}{suffix}"


def _mark_status(text: str, status: PeriodStatus | None, lang: str) -> str:
    marker, _ = format_period_status_marker(status, lang=lang)
    return f"{text}{marker}"


def render_console_report(curated: CuratedDataset, *, lang: str = "en") -> None:
    """Render an 80-column executive IT labour-market summary in EN or ES."""
    con = get_console()
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED

    ict_es = curated.ict_share_spain
    ict_rank = curated.ict_share_ranking
    ine_q = curated.sector_ine_quarterly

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
        _mark_status(_fmt_num(ine_q.latest_value, 1, "k"), ine_q.latest_status, lang)
        if ine_q
        else "—"
    )
    ine_period = f" ({ine_q.latest_period})" if ine_q and ine_q.latest_period else ""

    kpi_lines = [
        f"{t('report.kpi_es_ict', lang)}: [primary]{es_share_txt}[/primary]{es_share_yr}",
        f"{t('report.kpi_eu_gap', lang)}: [accent]{gap_txt}[/accent]   "
        f"{t('report.kpi_eu_rank', lang)}: [primary]{rank_txt}[/primary]",
        f"{t('report.kpi_ine_sector', lang)}: [primary]{ine_txt}[/primary]{ine_period}",
    ]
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

    if ine_q and ine_q.points:
        itable = Table(title=t("report.ine_title", lang), box=box_style, width=80)
        itable.add_column(t("report.col_period", lang), style="code", no_wrap=True, width=10)
        itable.add_column(t("report.col_value", lang), justify="right", no_wrap=True, width=14)
        itable.add_column(t("report.col_unit", lang), no_wrap=True, width=10)
        itable.add_column(t("report.col_status", lang), no_wrap=True, width=14)
        for pt in ine_q.points[-8:]:
            _, status_label = format_period_status_marker(pt.status, lang=lang)
            itable.add_row(
                pt.period,
                _mark_status(_fmt_num(pt.value, 1), pt.status, lang),
                pt.unit,
                status_label,
            )
        con.print(itable)

    con.print(f"[muted]* {t('report.footnote_partial', lang)}[/muted]")
    render_provenance_table(curated.manifest, lang=lang)
