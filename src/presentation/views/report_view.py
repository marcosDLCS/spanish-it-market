"""80-column, NO_COLOR-safe Rich console summary report for Spanish IT Market (sim)."""

from __future__ import annotations

from rich import box
from rich.panel import Panel
from rich.table import Table

from src.curation.curator import CuratedDataset
from src.domain.sources import PeriodStatus
from src.presentation.console import get_console, is_plain_mode
from src.presentation.views.common import render_provenance_table


def _fmt_num(val: float | None, decimals: int = 1, suffix: str = "") -> str:
    if val is None:
        return "—"
    return f"{val:,.{decimals}f}{suffix}"


def _fmt_signed(val: float | None, decimals: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{decimals}f}{suffix}"


def _mark_status(text: str, status: PeriodStatus | None) -> str:
    if status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
        return f"{text}*"
    return text


def render_console_report(curated: CuratedDataset, *, lang: str = "en") -> None:
    """Render an 80-column executive IT labour-market summary in EN or ES."""
    is_es = lang == "es"
    con = get_console()
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED

    ict_es = curated.ict_share_spain
    ict_rank = curated.ict_share_ranking
    ine_q = curated.sector_ine_quarterly

    es_share_txt = (
        _mark_status(_fmt_num(ict_es.latest_value, 1, "%"), ict_es.latest_status) if ict_es else "—"
    )
    es_share_yr = f" ({ict_es.end_year})" if ict_es and ict_es.end_year else ""
    gap_txt = _fmt_signed(ict_rank.spain_minus_eu27, 2, " pp") if ict_rank else "—"
    rank_txt = (
        f"#{ict_rank.spain_rank}/{ict_rank.total_countries}"
        if ict_rank and ict_rank.spain_rank
        else "—"
    )
    ine_txt = (
        _mark_status(_fmt_num(ine_q.latest_value, 1, "k"), ine_q.latest_status) if ine_q else "—"
    )
    ine_period = f" ({ine_q.latest_period})" if ine_q and ine_q.latest_period else ""

    kpi_lines = [
        f"{'Especialistas TIC ES' if is_es else 'Spain ICT Specialists'}: [primary]{es_share_txt}[/primary]{es_share_yr}",
        f"{'Brecha vs. UE-27' if is_es else 'Gap vs. EU-27'}: [accent]{gap_txt}[/accent]   "
        f"{'Ranking UE-27' if is_es else 'EU-27 Rank'}: [primary]{rank_txt}[/primary]",
        f"{'Sector TI INE EPA (Sec. J)' if is_es else 'IT Sector INE EPA (Sec. J)'}: "
        f"[primary]{ine_txt}[/primary]{ine_period}",
    ]
    if curated.sepe_cno_summaries:
        s0 = curated.sepe_cno_summaries[0]
        sepe_val = _mark_status(_fmt_num(s0.latest_value, 0), s0.latest_status)
        kpi_lines.append(
            f"{'SEPE Paro TI (CNO-11)' if is_es else 'SEPE IT Unemp. (CNO-11)'}: "
            f"[primary]{sepe_val}[/primary] ({s0.latest_period or '—'})"
        )
    if curated.sepe_cnae_summaries:
        c0 = curated.sepe_cnae_summaries[0]
        sepe_cval = _mark_status(_fmt_num(c0.latest_value, 0), c0.latest_status)
        kpi_lines.append(
            f"{'SEPE Sector TI (CNAE 62-63)' if is_es else 'SEPE IT Sector (CNAE 62-63)'}: "
            f"[primary]{sepe_cval}[/primary] ({c0.latest_period or '—'})"
        )

    con.print(
        Panel(
            "\n".join(kpi_lines),
            title=(
                "MERCADO TI ESPAÑOL — RESUMEN 5 AÑOS"
                if is_es
                else "SPANISH IT MARKET — 5-YEAR SUMMARY"
            ),
            box=box_style,
            width=80,
        )
    )

    if ict_rank and ict_rank.benchmarks:
        bench_title = (
            f"ESPECIALISTAS TIC (ISCO-08) — COMPARATIVA UE ({ict_rank.year or '—'})"
            if is_es
            else f"ICT SPECIALISTS (ISCO-08) — EU BENCHMARK ({ict_rank.year or '—'})"
        )
        table = Table(title=bench_title, box=box_style, width=80)
        table.add_column("Geo", style="code", no_wrap=True, width=10)
        table.add_column("Valor" if is_es else "Value", justify="right", no_wrap=True, width=10)
        table.add_column("vs ES", justify="right", no_wrap=True, width=10)
        table.add_column(
            "vs UE-27" if is_es else "vs EU-27", justify="right", no_wrap=True, width=10
        )
        table.add_column("Rank", justify="right", no_wrap=True, width=8)
        table.add_column("Est." if is_es else "Flag", no_wrap=True, width=12)

        for row in ict_rank.benchmarks:
            rank_cell = f"#{row.rank}" if row.rank is not None else "—"
            flag_cell = row.status.value if row.status else "missing"
            table.add_row(
                row.geo,
                _mark_status(_fmt_num(row.value, 1, "%"), row.status),
                _fmt_signed(row.gap_vs_spain, 1, ""),
                _fmt_signed(row.gap_vs_eu27, 1, ""),
                rank_cell,
                flag_cell,
            )
        con.print(table)

    if ine_q and ine_q.points:
        ine_title = (
            "SECTOR TI (NACE/CNAE J) — INE EPA TRIMESTRAL"
            if is_es
            else "IT SECTOR (NACE/CNAE J) — INE EPA QUARTERLY"
        )
        itable = Table(title=ine_title, box=box_style, width=80)
        itable.add_column("Periodo" if is_es else "Period", style="code", no_wrap=True, width=10)
        itable.add_column("Valor" if is_es else "Value", justify="right", no_wrap=True, width=14)
        itable.add_column("Unidad" if is_es else "Unit", no_wrap=True, width=10)
        itable.add_column("Estado" if is_es else "Status", no_wrap=True, width=14)
        for pt in ine_q.points[-8:]:
            itable.add_row(
                pt.period,
                _mark_status(_fmt_num(pt.value, 1), pt.status),
                pt.unit,
                pt.status.value,
            )
        con.print(itable)

    con.print(
        "[muted]* "
        + (
            "Provisional o incompleto: excluido de variaciones interanuales completas."
            if is_es
            else "Provisional or incomplete period: excluded from full-year YoY deltas."
        )
        + "[/muted]"
    )
    render_provenance_table(curated.manifest, lang=lang)
