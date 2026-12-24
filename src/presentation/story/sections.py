"""Reusable HTML5 section, table, glossary, and SEPE block builders."""

from __future__ import annotations

from html import escape

from src.curation.metrics import MonthlyEvolutionSummary, SepeAnnualSnapshotSummary
from src.domain.models import TimeSeriesPoint
from src.domain.sources import PeriodStatus
from src.presentation.story.charts import render_sepe_annual_bar_svg, render_sepe_monthly_svg
from src.presentation.views.common import format_number, format_period_status_marker, format_signed

_SEPE_MONTHLY_TITLE_KEYS: dict[str, str] = {
    "sepe_cno11_paro_registrado": "sepe_title_cno_unemp",
    "sepe_cno11_contratos_registrados": "sepe_title_cno_contracts",
    "sepe_cnae09_paro_registrado": "sepe_title_cnae_unemp",
    "sepe_cnae09_contratos_registrados": "sepe_title_cnae_contracts",
}


def status_pill_html(status: PeriodStatus | None, *, lang: str) -> str:
    """Render an accessible status pill reflecting final, provisional, or missing periods."""
    _, label = format_period_status_marker(status, lang=lang)
    if status is PeriodStatus.FINAL:
        cls = "status-pill status-final"
    elif status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
        cls = "status-pill status-partial"
    else:
        cls = "status-pill status-missing"
    return f'<span class="{cls}">{escape(label)}</span>'


def resolve_sepe_monthly_heading(
    indicator_id: str,
    ui: dict[str, str],
) -> tuple[str | None, str]:
    """Return a clean human-readable bilingual heading for a SEPE monthly series."""
    key = _SEPE_MONTHLY_TITLE_KEYS.get(indicator_id)
    if key is not None and key in ui:
        return key, ui[key]
    lowered = indicator_id.lower()
    if "cnae" in lowered and "contrato" in lowered:
        return "sepe_title_cnae_contracts", ui["sepe_title_cnae_contracts"]
    if "cnae" in lowered and "paro" in lowered:
        return "sepe_title_cnae_unemp", ui["sepe_title_cnae_unemp"]
    if "cno" in lowered and "contrato" in lowered:
        return "sepe_title_cno_contracts", ui["sepe_title_cno_contracts"]
    if "cno" in lowered and "paro" in lowered:
        return "sepe_title_cno_unemp", ui["sepe_title_cno_unemp"]
    humanized = indicator_id.replace("_", " ").strip().title()
    return None, f"SEPE — {humanized}"


def render_cno_glossary_html(ui: dict[str, str]) -> str:
    """Render a refined two-column broadsheet explanation of CNO-11 27 and 38."""
    return (
        '<div class="cno-glossary">'
        '<div class="cno-card">'
        f'<span class="cno-code" data-i18n="cno27_code">{escape(ui["cno27_code"])}</span>'
        f'<p class="cno-title" data-i18n="cno27_title">{escape(ui["cno27_title"])}</p>'
        f'<p class="cno-desc" data-i18n="cno27_desc">{escape(ui["cno27_desc"])}</p>'
        "</div>"
        '<div class="cno-card cno-38">'
        f'<span class="cno-code" data-i18n="cno38_code">{escape(ui["cno38_code"])}</span>'
        f'<p class="cno-title" data-i18n="cno38_title">{escape(ui["cno38_title"])}</p>'
        f'<p class="cno-desc" data-i18n="cno38_desc">{escape(ui["cno38_desc"])}</p>'
        "</div>"
        "</div>"
    )


def render_bar_legend_html(ui: dict[str, str], accent_var: str) -> str:
    """Render the complete vs. partial hatched-bar legend."""
    return (
        '<div class="legend">'
        f'<span><i class="legend-bar-swatch" style="background:{accent_var}"></i>'
        f'<span data-i18n="legend_bar_final">{escape(ui["legend_bar_final"])}</span></span>'
        '<span><i class="legend-bar-swatch legend-bar-hatch"></i>'
        f'<span data-i18n="legend_bar_partial">{escape(ui["legend_bar_partial"])}</span></span>'
        "</div>"
    )


def render_cno_breakdown_details(
    *,
    summary_key: str,
    ui: dict[str, str],
    lang: str,
    total_points: tuple[TimeSeriesPoint, ...],
    cno27_points: tuple[TimeSeriesPoint, ...],
    cno38_points: tuple[TimeSeriesPoint, ...],
    decimals: int,
    suffix: str,
) -> str:
    """Render expandable HTML details table for CNO-11 27 / 38 / Total series."""
    map_27 = {p.period: p for p in cno27_points}
    map_38 = {p.period: p for p in cno38_points}
    rows_html = ""
    for pt in total_points:
        p27 = map_27.get(pt.period)
        p38 = map_38.get(pt.period)
        mark = "*" if pt.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        rows_html += (
            f'<tr><td class="mono">{escape(pt.period)}</td>'
            f'<td class="num">{escape(format_number(p27.value, decimals, suffix) if p27 else "—")}</td>'
            f'<td class="num">{escape(format_number(p38.value, decimals, suffix) if p38 else "—")}</td>'
            f'<td class="num">{escape(format_number(pt.value, decimals, suffix) + mark)}</td>'
            f"<td>{status_pill_html(pt.status, lang=lang)}</td></tr>"
        )
    return (
        f'<details class="data-details">'
        f'<summary data-i18n="{summary_key}">{escape(ui[summary_key])}</summary>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th data-i18n="col_period">{escape(ui["col_period"])}</th>'
        f'<th class="num" data-i18n="col_cno27">{escape(ui["col_cno27"])}</th>'
        f'<th class="num" data-i18n="col_cno38">{escape(ui["col_cno38"])}</th>'
        f'<th class="num" data-i18n="col_total_tic">{escape(ui["col_total_tic"])}</th>'
        f'<th data-i18n="col_status">{escape(ui["col_status"])}</th>'
        f"</tr></thead><tbody>{rows_html}</tbody></table></div></details>"
    )


def render_sepe_annual_block(
    summary: SepeAnnualSnapshotSummary,
    *,
    heading_key: str,
    details_key: str,
    ui: dict[str, str],
    lang: str,
    accent_var: str,
) -> str:
    """Render a SEPE 5-year annual CNO-11 bar chart card with pills and details table."""
    pills: list[str] = []
    if summary.latest_period:
        pills.append(f'<span class="meta-pill">{escape(summary.latest_period)}</span>')
    if summary.yoy_pct is not None and summary.latest_final_year is not None:
        pills.append(
            f'<span class="meta-pill">YoY {summary.latest_final_year}: '
            f"{escape(format_signed(summary.yoy_pct, 1, '%'))}</span>"
        )
    if summary.cagr_pct is not None:
        pills.append(
            f'<span class="meta-pill">CAGR: {escape(format_signed(summary.cagr_pct, 1, "%"))}</span>'
        )
    pills_html = f'<div class="meta-pills">{"".join(pills)}</div>' if pills else ""
    svg = render_sepe_annual_bar_svg(
        summary,
        title=ui[heading_key],
        desc=ui["ch4_ict_note"],
        accent_var=accent_var,
    )
    details = render_cno_breakdown_details(
        summary_key=details_key,
        ui=ui,
        lang=lang,
        total_points=summary.points,
        cno27_points=summary.cno27_points,
        cno38_points=summary.cno38_points,
        decimals=0,
        suffix="",
    )
    return (
        '<div class="chart-card">'
        '<div class="chart-card-header">'
        f'<h3 data-i18n="{heading_key}">{escape(ui[heading_key])}</h3>'
        f"{pills_html}"
        "</div>"
        f'<div class="chart-wrap">{svg}</div>'
        f"{render_bar_legend_html(ui, accent_var)}"
        f"{details}"
        "</div>"
    )


def render_sepe_monthly_block(
    summary: MonthlyEvolutionSummary,
    *,
    ui: dict[str, str],
) -> str:
    """Render a SEPE monthly evolution bar chart card."""
    i18n_key, title = resolve_sepe_monthly_heading(summary.indicator_id, ui)
    accent_var = (
        "var(--accent-eu)" if "contrato" in summary.indicator_id.lower() else "var(--accent-es)"
    )
    data_attr = f' data-i18n="{i18n_key}"' if i18n_key else ""
    pills_html = (
        f'<div class="meta-pills"><span class="meta-pill">{escape(summary.latest_period)}</span></div>'
        if summary.latest_period
        else ""
    )
    svg = render_sepe_monthly_svg(
        summary,
        title=title,
        desc=f"{title} ({summary.unit}).",
        accent_var=accent_var,
    )
    return (
        '<div class="chart-card">'
        '<div class="chart-card-header">'
        f"<h3{data_attr}>{escape(title)}</h3>"
        f"{pills_html}"
        "</div>"
        f'<div class="chart-wrap">{svg}</div>'
        f"{render_bar_legend_html(ui, accent_var)}"
        "</div>"
    )
