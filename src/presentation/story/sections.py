"""Reusable HTML5 section, table, glossary, and SEPE block builders."""

from __future__ import annotations

from html import escape

from src.curation.curator import CuratedDataset
from src.curation.metrics import MonthlyEvolutionSummary, SepeAnnualSnapshotSummary
from src.domain.models import SourceMetadata, TimeSeriesPoint
from src.domain.sources import PeriodStatus
from src.presentation.story.charts import (
    render_sepe_annual_bar_svg,
    render_sepe_monthly_svg,
    render_spain_vs_eu27_line_svg,
)
from src.presentation.views.common import (
    format_number,
    format_period_status_marker,
    format_provenance_html,
    format_signed,
)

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


def render_gender_section_html(
    curated: CuratedDataset,
    *,
    ui: dict[str, str],
    lang: str,
    euro_sex_meta: SourceMetadata | None,
    ine_meta: SourceMetadata | None,
) -> str:
    """Render the ICT Specialists gender-gap chapter strictly under ict_specialists_isco."""
    gf_es = curated.ict_female_share_spain
    gf_eu = curated.ict_female_share_eu27
    ine_f = curated.ine_ict_female_share_quarterly
    if not ((gf_es and gf_es.points) or (ine_f and ine_f.latest_value is not None)):
        return ""

    svg = (
        render_spain_vs_eu27_line_svg(
            gf_es.points,
            gf_eu.points if gf_eu else (),
            title=ui["gender_title"],
            desc=ui["gender_note"],
            unit_suffix="%",
        )
        if gf_es and gf_es.points
        else ""
    )
    details_html = ""
    if gf_es and gf_es.points:
        es_by_p = {p.period: p for p in gf_es.points}
        eu_by_p = {p.period: p for p in (gf_eu.points if gf_eu else ())}
        rows = ""
        for period in sorted(set(es_by_p) | set(eu_by_p)):
            pe = es_by_p.get(period)
            pu = eu_by_p.get(period)
            me, _ = format_period_status_marker(pe.status if pe else None, lang=lang)
            mu, _ = format_period_status_marker(pu.status if pu else None, lang=lang)
            rows += (
                f'<tr><td class="mono">{escape(period)}</td>'
                f'<td class="num">{escape((format_number(pe.value, 1, "%") + me) if pe else "—")}</td>'
                f'<td class="num">{escape((format_number(pu.value, 1, "%") + mu) if pu else "—")}</td>'
                f"<td>{status_pill_html(pe.status if pe else (pu.status if pu else None), lang=lang)}</td></tr>"
            )
        details_html = (
            f'<details class="data-details">'
            f'<summary data-i18n="details_gender">{escape(ui["details_gender"])}</summary>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr>'
            f'<th data-i18n="col_period">{escape(ui["col_period"])}</th>'
            f'<th class="num" data-i18n="col_es_val">{escape(ui["col_es_val"])}</th>'
            f'<th class="num" data-i18n="col_eu_val">{escape(ui["col_eu_val"])}</th>'
            f'<th data-i18n="col_status">{escape(ui["col_status"])}</th>'
            f"</tr></thead><tbody>{rows}</tbody></table></div></details>"
        )

    ine_note = ""
    if ine_f and ine_f.latest_value is not None and ine_f.latest_period:
        txt = ui["gender_ine_note"].format(
            value=format_number(ine_f.latest_value, 1),
            period=ine_f.latest_period,
        )
        ine_note = f'<p class="chart-note">{escape(txt)}</p>'

    chart_block = f'<div class="chart-wrap">{svg}</div>' if svg else ""
    legend_block = (
        '<div class="legend">'
        f'<span><i class="legend-swatch" style="background:var(--accent-es)"></i>'
        f'<span data-i18n="legend_es">{escape(ui["legend_es"])}</span></span>'
        f'<span><i class="legend-swatch" style="background:var(--accent-eu)"></i>'
        f'<span data-i18n="legend_eu">{escape(ui["legend_eu"])}</span></span>'
        f'<span><i class="legend-swatch legend-hollow"></i>'
        f'<span data-i18n="legend_prov">{escape(ui["legend_prov"])}</span></span>'
        "</div>"
        if svg
        else ""
    )
    prov_html = format_provenance_html(euro_sex_meta, lang=lang) + (
        format_provenance_html(ine_meta, lang=lang) if ine_f and ine_meta else ""
    )
    return (
        '<section class="chapter" aria-labelledby="gender-heading">'
        '<div class="chapter-header"><div class="chapter-title-wrap">'
        f'<div class="chapter-kicker" data-i18n="gender_kicker">{escape(ui["gender_kicker"])}</div>'
        f'<h2 id="gender-heading" data-i18n="gender_title">{escape(ui["gender_title"])}</h2>'
        '</div><span class="badge badge-isco" data-i18n="gender_badge">'
        f"{escape(ui['gender_badge'])}</span></div>"
        f'<p class="takeaway" data-i18n="gender_takeaway">{escape(ui["gender_takeaway"])}</p>'
        f"{chart_block}{legend_block}"
        f'<p class="chart-note" data-i18n="gender_note">{escape(ui["gender_note"])}</p>'
        f"{ine_note}{details_html}{prov_html}</section>"
    )


def render_labour_cost_section_html(
    curated: CuratedDataset,
    *,
    ui: dict[str, str],
    lang: str,
    euro_lc_meta: SourceMetadata | None,
    ine_etcl_meta: SourceMetadata | None,
) -> str:
    """Render IT-sector hourly labour cost chapter strictly under it_sector_nace_j62."""
    lc_es = curated.sector_labour_cost_spain
    lc_eu = curated.sector_labour_cost_eu27
    etcl_total = curated.sector_ine_etcl_total
    etcl_wage = curated.sector_ine_etcl_wage
    if not ((lc_es and lc_es.points) or (etcl_total and etcl_total.latest_value is not None)):
        return ""

    svg = (
        render_spain_vs_eu27_line_svg(
            lc_es.points,
            lc_eu.points if lc_eu else (),
            title=ui["cost_title"],
            desc=ui["cost_note"],
            unit_suffix="€",
        )
        if lc_es and lc_es.points
        else ""
    )
    details_html = ""
    if lc_es and lc_es.points:
        es_by_p = {p.period: p for p in lc_es.points}
        eu_by_p = {p.period: p for p in (lc_eu.points if lc_eu else ())}
        rows = ""
        for period in sorted(set(es_by_p) | set(eu_by_p)):
            pe = es_by_p.get(period)
            pu = eu_by_p.get(period)
            me, _ = format_period_status_marker(pe.status if pe else None, lang=lang)
            mu, _ = format_period_status_marker(pu.status if pu else None, lang=lang)
            rows += (
                f'<tr><td class="mono">{escape(period)}</td>'
                f'<td class="num">{escape((format_number(pe.value, 1, " €/h") + me) if pe else "—")}</td>'
                f'<td class="num">{escape((format_number(pu.value, 1, " €/h") + mu) if pu else "—")}</td>'
                f"<td>{status_pill_html(pe.status if pe else (pu.status if pu else None), lang=lang)}</td></tr>"
            )
        details_html = (
            f'<details class="data-details">'
            f'<summary data-i18n="details_cost">{escape(ui["details_cost"])}</summary>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr>'
            f'<th data-i18n="col_period">{escape(ui["col_period"])}</th>'
            f'<th class="num" data-i18n="col_es_val">{escape(ui["col_es_val"])}</th>'
            f'<th class="num" data-i18n="col_eu_val">{escape(ui["col_eu_val"])}</th>'
            f'<th data-i18n="col_status">{escape(ui["col_status"])}</th>'
            f"</tr></thead><tbody>{rows}</tbody></table></div></details>"
        )

    etcl_note = ""
    if etcl_total and etcl_total.latest_value is not None and etcl_total.latest_period:
        wage_txt = format_number(etcl_wage.latest_value, 2) if etcl_wage else "—"
        txt = ui["cost_etcl_note"].format(
            period=etcl_total.latest_period,
            total=format_number(etcl_total.latest_value, 2),
            wage=wage_txt,
        )
        etcl_note = f'<p class="chart-note">{escape(txt)}</p>'

    chart_block = f'<div class="chart-wrap">{svg}</div>' if svg else ""
    legend_block = (
        '<div class="legend">'
        f'<span><i class="legend-swatch" style="background:var(--accent-es)"></i>'
        f'<span data-i18n="legend_es">{escape(ui["legend_es"])}</span></span>'
        f'<span><i class="legend-swatch" style="background:var(--accent-eu)"></i>'
        f'<span data-i18n="legend_eu">{escape(ui["legend_eu"])}</span></span>'
        f'<span><i class="legend-swatch legend-hollow"></i>'
        f'<span data-i18n="legend_prov">{escape(ui["legend_prov"])}</span></span>'
        "</div>"
        if svg
        else ""
    )
    prov_html = format_provenance_html(euro_lc_meta, lang=lang) + format_provenance_html(
        ine_etcl_meta, lang=lang
    )
    return (
        '<section class="chapter" aria-labelledby="cost-heading">'
        '<div class="chapter-header"><div class="chapter-title-wrap">'
        f'<div class="chapter-kicker" data-i18n="cost_kicker">{escape(ui["cost_kicker"])}</div>'
        f'<h2 id="cost-heading" data-i18n="cost_title">{escape(ui["cost_title"])}</h2>'
        '</div><span class="badge badge-nace" data-i18n="cost_badge">'
        f"{escape(ui['cost_badge'])}</span></div>"
        f'<p class="takeaway" data-i18n="cost_takeaway">{escape(ui["cost_takeaway"])}</p>'
        f"{chart_block}{legend_block}"
        f'<p class="chart-note" data-i18n="cost_note">{escape(ui["cost_note"])}</p>'
        f"{etcl_note}{details_html}{prov_html}</section>"
    )
