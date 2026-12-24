"""Editorial broadsheet HTML5 renderer for the bilingual Spanish IT Market report."""

from __future__ import annotations

from html import escape

from src.curation.curator import CuratedDataset
from src.curation.metrics import MonthlyEvolutionSummary, SepeAnnualSnapshotSummary
from src.domain.models import SourceMetadata, TimeSeriesPoint
from src.domain.sources import DataSource, PeriodStatus
from src.presentation.story.charts import (
    render_ine_quarterly_line_svg,
    render_peer_comparison_bar_svg,
    render_sepe_annual_bar_svg,
    render_sepe_monthly_svg,
    render_spain_vs_eu27_line_svg,
)
from src.presentation.story.i18n import build_story_i18n
from src.presentation.story.scripts import render_story_script
from src.presentation.story.styles import SIM_CSS_STYLES, SIM_FAVICON_DATA_URI
from src.presentation.views.common import (
    format_official_link_html,
    format_period_status_marker,
    format_provenance_html,
)
from src.version import get_version

_SEPE_MONTHLY_TITLE_KEYS: dict[str, str] = {
    "sepe_cno11_paro_registrado": "sepe_title_cno_unemp",
    "sepe_cno11_contratos_registrados": "sepe_title_cno_contracts",
    "sepe_cnae09_paro_registrado": "sepe_title_cnae_unemp",
    "sepe_cnae09_contratos_registrados": "sepe_title_cnae_contracts",
}


def _fmt(val: float | None, decimals: int = 1, suffix: str = "") -> str:
    if val is None:
        return "—"
    return f"{val:,.{decimals}f}{suffix}"


def _fmt_signed(val: float | None, decimals: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{decimals}f}{suffix}"


def _find_entry(
    curated: CuratedDataset,
    source: DataSource,
    dataset_prefix: str = "",
) -> SourceMetadata | None:
    for entry in curated.manifest.entries:
        if entry.source is source and entry.dataset_id.startswith(dataset_prefix):
            return entry
    return None


def _build_editorial_takeaways(curated: CuratedDataset) -> dict[str, dict[str, str]]:
    """Derive 1-sentence, strictly data-backed EN & ES takeaways from curated official figures."""
    en: dict[str, str] = {}
    es: dict[str, str] = {}

    # Chapter 1: Spain vs EU-27 ICT specialists share
    ict_es = curated.ict_share_spain
    ict_eu = curated.ict_share_eu27
    if ict_es and ict_es.latest_value is not None and ict_es.end_year is not None:
        valid_es = [p for p in ict_es.points if p.value is not None]
        first_es = valid_es[0] if valid_es else None
        delta_en = ""
        delta_es = ""
        if first_es is not None and first_es.value is not None and first_es.year != ict_es.end_year:
            diff = ict_es.latest_value - first_es.value
            delta_en = f", moving {_fmt_signed(diff, 1, ' pp')} since {first_es.year}"
            delta_es = f" ({_fmt_signed(diff, 1, ' pp')} desde {first_es.year})"
        gap_en = ""
        gap_es = ""
        if ict_eu and ict_eu.latest_value is not None:
            gap = ict_es.latest_value - ict_eu.latest_value
            rel_en = "below" if gap < 0 else ("above" if gap > 0 else "equal to")
            rel_es = (
                "por debajo de" if gap < 0 else ("por encima de" if gap > 0 else "en línea con")
            )
            gap_en = (
                f", standing {abs(gap):.2f} pp {rel_en} the EU-27 average "
                f"({ict_eu.latest_value:.1f}%)"
            )
            gap_es = f", {abs(gap):.2f} pp {rel_es} la media UE-27 ({ict_eu.latest_value:.1f}%)"
        star = (
            "*"
            if ict_es.latest_status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE)
            else ""
        )
        en["ch1_takeaway"] = (
            f"ICT specialists accounted for {ict_es.latest_value:.1f}%{star} of total employment "
            f"in Spain in {ict_es.end_year}{delta_en}{gap_en}."
        )
        es["ch1_takeaway"] = (
            f"Los especialistas TIC representaron el {ict_es.latest_value:.1f}%{star} del empleo "
            f"total en España en {ict_es.end_year}{delta_es}{gap_es}."
        )

    # Chapter 2: EU-27 ranking & leader
    ranking = curated.ict_share_ranking
    if ranking and ranking.spain_rank is not None and ranking.total_countries > 0 and ranking.year:
        leader = ranking.full_ranking[0] if ranking.full_ranking else None
        leader_en = (
            f" Behind EU leader {leader[1]} ({leader[2]:.1f}%), the gap reflects structural "
            "room to catch up."
            if leader and leader[1] != "ES"
            else ""
        )
        leader_es = (
            f" Frente al líder europeo {leader[1]} ({leader[2]:.1f}%), la distancia muestra "
            "margen estructural de convergencia."
            if leader and leader[1] != "ES"
            else ""
        )
        es_val_txt = f" ({ranking.spain_value:.1f}%)" if ranking.spain_value is not None else ""
        en["ch2_takeaway"] = (
            f"In {ranking.year}, Spain placed #{ranking.spain_rank} of {ranking.total_countries} "
            f"EU member states{es_val_txt}.{leader_en}"
        )
        es["ch2_takeaway"] = (
            f"En {ranking.year}, España ocupó el puesto #{ranking.spain_rank} de "
            f"{ranking.total_countries} Estados miembros de la UE{es_val_txt}.{leader_es}"
        )

    # Chapter 3: INE EPA ICT occupations (or Section J fallback)
    ine_ict = curated.ine_ict_quarterly
    if ine_ict and ine_ict.latest_value is not None and ine_ict.latest_period:
        c27 = (
            curated.ine_ict_cno27_quarterly.latest_value
            if curated.ine_ict_cno27_quarterly
            else None
        )
        c38 = (
            curated.ine_ict_cno38_quarterly.latest_value
            if curated.ine_ict_cno38_quarterly
            else None
        )
        split_en = (
            f" ({c27:.1f}k professionals in CNO 27 and {c38:.1f}k technicians in CNO 38)"
            if c27 is not None and c38 is not None
            else ""
        )
        split_es = (
            f" ({c27:.1f}k profesionales CNO 27 y {c38:.1f}k técnicos CNO 38)"
            if c27 is not None and c38 is not None
            else ""
        )
        yoy_en = (
            f", {_fmt_signed(ine_ict.latest_yoy_pct, 1, '%')} YoY"
            if ine_ict.latest_yoy_pct is not None
            else ""
        )
        yoy_es = (
            f", {_fmt_signed(ine_ict.latest_yoy_pct, 1, '%')} interanual"
            if ine_ict.latest_yoy_pct is not None
            else ""
        )
        en["ch3_takeaway"] = (
            f"Across all Spanish industries, ICT occupations reached "
            f"{ine_ict.latest_value:.1f}k employed workers in {ine_ict.latest_period}"
            f"{yoy_en}{split_en}."
        )
        es["ch3_takeaway"] = (
            f"En el conjunto de la economía española, las ocupaciones TIC alcanzaron "
            f"{ine_ict.latest_value:.1f}k ocupados en {ine_ict.latest_period}{yoy_es}{split_es}."
        )
    elif curated.sector_ine_quarterly and curated.sector_ine_quarterly.latest_value is not None:
        sq = curated.sector_ine_quarterly
        period = sq.latest_period or "—"
        en["ch3_takeaway"] = (
            f"Employment inside Information & Communication enterprises reached "
            f"{sq.latest_value:.1f}k workers in {period}."
        )
        es["ch3_takeaway"] = (
            f"El empleo en empresas de Información y Comunicaciones alcanzó "
            f"{sq.latest_value:.1f}k personas en {period}."
        )

    # Chapter 4: SEPE 5-year registered unemployment & contracts
    su = curated.sepe_cno_unemployment
    sc = curated.sepe_cno_contracts
    if su and su.points:
        finals = [p for p in su.points if p.is_complete_for_yoy and p.value is not None]
        parts_en: list[str] = []
        parts_es: list[str] = []
        if len(finals) >= 2 and finals[0].value is not None and finals[-1].value is not None:
            yoy_en = f" (YoY {_fmt_signed(su.yoy_pct, 1, '%')})" if su.yoy_pct is not None else ""
            yoy_es = (
                f" ({_fmt_signed(su.yoy_pct, 1, '%')} interanual)" if su.yoy_pct is not None else ""
            )
            parts_en.append(
                f"Registered ICT unemployment rose from {finals[0].value:,.0f} ({finals[0].period}) "
                f"to {finals[-1].value:,.0f} ({finals[-1].period}){yoy_en}"
                if finals[-1].value >= finals[0].value
                else f"Registered ICT unemployment fell from {finals[0].value:,.0f} "
                f"({finals[0].period}) to {finals[-1].value:,.0f} ({finals[-1].period}){yoy_en}"
            )
            parts_es.append(
                f"El paro registrado TIC pasó de {finals[0].value:,.0f} ({finals[0].period}) "
                f"a {finals[-1].value:,.0f} ({finals[-1].period}){yoy_es}"
            )
        if su.latest_status is PeriodStatus.INCOMPLETE and su.latest_value is not None:
            parts_en.append(f"with partial YTD {su.latest_period} at {su.latest_value:,.0f}*")
            parts_es.append(
                f"con un avance parcial en {su.latest_period} de {su.latest_value:,.0f}*"
            )
        if sc and sc.latest_final_value is not None and sc.latest_final_year is not None:
            parts_en.append(
                f"while {sc.latest_final_year} closed at {sc.latest_final_value:,.0f} "
                "cumulative contracts"
            )
            parts_es.append(
                f"mientras {sc.latest_final_year} cerró con {sc.latest_final_value:,.0f} "
                "contratos acumulados"
            )
        if parts_en:
            en["ch4_takeaway"] = ", ".join(parts_en) + "."
            es["ch4_takeaway"] = ", ".join(parts_es) + "."

    return {"en": en, "es": es}


def _status_pill_html(status: PeriodStatus | None, *, lang: str) -> str:
    _, label = format_period_status_marker(status, lang=lang)
    if status is PeriodStatus.FINAL:
        cls = "status-pill status-final"
    elif status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
        cls = "status-pill status-partial"
    else:
        cls = "status-pill status-missing"
    return f'<span class="{cls}">{escape(label)}</span>'


def _resolve_sepe_monthly_heading(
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


def _render_cno_glossary_html(ui: dict[str, str]) -> str:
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


def _render_bar_legend_html(ui: dict[str, str], accent_var: str) -> str:
    return (
        '<div class="legend">'
        f'<span><i class="legend-bar-swatch" style="background:{accent_var}"></i>'
        f'<span data-i18n="legend_bar_final">{escape(ui["legend_bar_final"])}</span></span>'
        '<span><i class="legend-bar-swatch legend-bar-hatch"></i>'
        f'<span data-i18n="legend_bar_partial">{escape(ui["legend_bar_partial"])}</span></span>'
        "</div>"
    )


def _render_cno_breakdown_details(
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
    map_27 = {p.period: p for p in cno27_points}
    map_38 = {p.period: p for p in cno38_points}
    rows_html = ""
    for pt in total_points:
        p27 = map_27.get(pt.period)
        p38 = map_38.get(pt.period)
        mark = "*" if pt.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        rows_html += (
            f'<tr><td class="mono">{escape(pt.period)}</td>'
            f'<td class="num">{escape(_fmt(p27.value, decimals, suffix) if p27 else "—")}</td>'
            f'<td class="num">{escape(_fmt(p38.value, decimals, suffix) if p38 else "—")}</td>'
            f'<td class="num">{escape(_fmt(pt.value, decimals, suffix) + mark)}</td>'
            f"<td>{_status_pill_html(pt.status, lang=lang)}</td></tr>"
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


def _render_sepe_annual_block(
    summary: SepeAnnualSnapshotSummary,
    *,
    heading_key: str,
    details_key: str,
    ui: dict[str, str],
    lang: str,
    accent_var: str,
) -> str:
    pills: list[str] = []
    if summary.latest_period:
        pills.append(f'<span class="meta-pill">{escape(summary.latest_period)}</span>')
    if summary.yoy_pct is not None and summary.latest_final_year is not None:
        pills.append(
            f'<span class="meta-pill">YoY {summary.latest_final_year}: '
            f"{escape(_fmt_signed(summary.yoy_pct, 1, '%'))}</span>"
        )
    if summary.cagr_pct is not None:
        pills.append(
            f'<span class="meta-pill">CAGR: {escape(_fmt_signed(summary.cagr_pct, 1, "%"))}</span>'
        )
    pills_html = f'<div class="meta-pills">{"".join(pills)}</div>' if pills else ""
    svg = render_sepe_annual_bar_svg(
        summary,
        title=ui[heading_key],
        desc=ui["ch4_ict_note"],
        accent_var=accent_var,
    )
    details = _render_cno_breakdown_details(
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
        f"{_render_bar_legend_html(ui, accent_var)}"
        f"{details}"
        "</div>"
    )


def _render_sepe_monthly_block(
    summary: MonthlyEvolutionSummary,
    *,
    ui: dict[str, str],
) -> str:
    i18n_key, title = _resolve_sepe_monthly_heading(summary.indicator_id, ui)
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
        f"{_render_bar_legend_html(ui, accent_var)}"
        "</div>"
    )


def generate_html_report(curated: CuratedDataset, *, lang: str = "en") -> str:
    """Render a 100% self-contained bilingual WCAG 2.1 AA broadsheet HTML report."""
    active_lang = "es" if lang.lower().startswith("es") else "en"
    version = get_version()
    catalog = build_story_i18n(version)
    takeaways = _build_editorial_takeaways(curated)
    catalog["en"].update(takeaways["en"])
    catalog["es"].update(takeaways["es"])
    ui = catalog[active_lang]

    ict_es = curated.ict_share_spain
    ict_eu = curated.ict_share_eu27
    ict_rank = curated.ict_share_ranking
    ine_ict = curated.ine_ict_quarterly
    ine_sec = curated.sector_ine_quarterly
    active_ine = ine_ict if ine_ict is not None else ine_sec
    has_ine_ict = ine_ict is not None

    euro_ict_meta = _find_entry(curated, DataSource.EUROSTAT, "isoc_sks_itspt")
    euro_sec_meta = _find_entry(curated, DataSource.EUROSTAT, "lfsa_egan2")
    ine_meta = _find_entry(curated, DataSource.INE)
    sepe_entries = [e for e in curated.manifest.entries if e.source is DataSource.SEPE]

    es_kpi_val = _fmt(ict_es.latest_value, 1, "%") if ict_es else "—"
    if ict_es and ict_es.latest_status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
        es_kpi_val += "*"
    es_kpi_meta = (
        f"{ict_es.end_year} · YoY: {_fmt_signed(ict_es.yoy_pct, 2, '%')}"
        if ict_es and ict_es.end_year
        else "—"
    )
    gap_kpi = _fmt_signed(ict_rank.spain_minus_eu27, 2, " pp") if ict_rank else "—"
    rank_kpi = (
        f"#{ict_rank.spain_rank} / {ict_rank.total_countries}"
        if ict_rank and ict_rank.spain_rank
        else "—"
    )
    ine_kpi = _fmt(active_ine.latest_value, 1, "k") if active_ine else "—"
    if active_ine and active_ine.latest_status in (
        PeriodStatus.PROVISIONAL,
        PeriodStatus.INCOMPLETE,
    ):
        ine_kpi += "*"
    ine_meta_txt = (
        f"{active_ine.latest_period} · YoY: {_fmt_signed(active_ine.latest_yoy_pct, 2, '%')}"
        if active_ine and active_ine.latest_period
        else "—"
    )
    ine_kpi_key = "kpi_ine_ict" if has_ine_ict else "kpi_ine_sector"

    sepe_kpi_card_html = ""
    if curated.sepe_cno_unemployment is not None:
        su = curated.sepe_cno_unemployment
        su_val = _fmt(su.latest_value, 0)
        if su.latest_status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
            su_val += "*"
        su_meta = (
            f"{su.latest_period} · YoY {su.latest_final_year}: {_fmt_signed(su.yoy_pct, 1, '%')}"
            if su.latest_period and su.latest_final_year and su.yoy_pct is not None
            else (su.latest_period or "—")
        )
        sepe_kpi_card_html = (
            '<div class="kpi-card kpi-sepe">'
            f'<div class="kpi-label" data-i18n="kpi_sepe_unemp">{escape(ui["kpi_sepe_unemp"])}</div>'
            f'<div class="kpi-value">{escape(su_val)}</div>'
            f'<div class="kpi-meta">{escape(su_meta)}</div>'
            "</div>"
        )

    ch1_svg = (
        render_spain_vs_eu27_line_svg(
            ict_es.points,
            ict_eu.points if ict_eu else (),
            title=ui["ch1_title"],
            desc=ui["ch1_note"],
            unit_suffix="%",
        )
        if ict_es and ict_es.points
        else f'<p class="kpi-meta" data-i18n="no_data">{escape(ui["no_data"])}</p>'
    )

    ch1_details_html = ""
    if ict_es and ict_es.points:
        es_by_p = {p.period: p for p in ict_es.points}
        eu_by_p = {p.period: p for p in (ict_eu.points if ict_eu else ())}
        ch1_rows = ""
        for period in sorted(set(es_by_p) | set(eu_by_p)):
            pe = es_by_p.get(period)
            pu = eu_by_p.get(period)
            marker_e, _ = format_period_status_marker(pe.status if pe else None, lang=active_lang)
            marker_u, _ = format_period_status_marker(pu.status if pu else None, lang=active_lang)
            es_txt = (_fmt(pe.value, 1, "%") + marker_e) if pe else "—"
            eu_txt = (_fmt(pu.value, 1, "%") + marker_u) if pu else "—"
            row_status = pe.status if pe else (pu.status if pu else None)
            ch1_rows += (
                f'<tr><td class="mono">{escape(period)}</td>'
                f'<td class="num">{escape(es_txt)}</td>'
                f'<td class="num">{escape(eu_txt)}</td>'
                f"<td>{_status_pill_html(row_status, lang=active_lang)}</td></tr>"
            )
        ch1_details_html = (
            f'<details class="data-details">'
            f'<summary data-i18n="details_ch1">{escape(ui["details_ch1"])}</summary>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr>'
            f'<th data-i18n="col_period">{escape(ui["col_period"])}</th>'
            f'<th class="num" data-i18n="col_es_val">{escape(ui["col_es_val"])}</th>'
            f'<th class="num" data-i18n="col_eu_val">{escape(ui["col_eu_val"])}</th>'
            f'<th data-i18n="col_status">{escape(ui["col_status"])}</th>'
            f"</tr></thead><tbody>{ch1_rows}</tbody></table></div></details>"
        )

    ch2_svg = (
        render_peer_comparison_bar_svg(
            ict_rank,
            title=ui["ch2_title"],
            desc=ui["ch2_note"],
            unit_suffix="%",
        )
        if ict_rank and ict_rank.benchmarks
        else f'<p class="kpi-meta" data-i18n="no_data">{escape(ui["no_data"])}</p>'
    )

    peer_rows_html = ""
    if ict_rank and ict_rank.benchmarks:
        for row in ict_rank.benchmarks:
            tr_cls = (
                ' class="row-es"'
                if row.geo == "ES"
                else (' class="row-eu"' if row.geo == "EU27_2020" else "")
            )
            val_txt = _fmt(row.value, 1, "%")
            if row.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE):
                val_txt += "*"
            peer_rows_html += (
                f"<tr{tr_cls}>"
                f'<td class="mono">{escape(row.geo)}</td>'
                f'<td class="num">{escape(val_txt)}</td>'
                f'<td class="num">{escape(_fmt_signed(row.gap_vs_spain, 2, " pp"))}</td>'
                f'<td class="num">{escape(_fmt_signed(row.gap_vs_eu27, 2, " pp"))}</td>'
                f'<td class="num">{f"#{row.rank}" if row.rank else "—"}</td>'
                f"<td>{_status_pill_html(row.status, lang=active_lang)}</td>"
                "</tr>"
            )

    ch3_title_key = "ch3_ict_title" if has_ine_ict else "ch3_title"
    ch3_badge_key = "ch3_ict_badge" if has_ine_ict else "ch3_badge"
    ch3_badge_cls = "badge badge-isco" if has_ine_ict else "badge badge-nace"
    ch3_note_key = "ch3_ict_note" if has_ine_ict else "ch3_note"
    nav_ch3_key = "nav_ch3_ict" if has_ine_ict else "nav_ch3"
    nav_ch4_key = (
        "nav_ch4_ict"
        if (curated.sepe_cno_unemployment or curated.sepe_cno_contracts)
        else "nav_ch4"
    )

    ch3_svg = (
        render_ine_quarterly_line_svg(
            active_ine.points,
            title=ui[ch3_title_key],
            desc=ui[ch3_note_key],
            unit_suffix="k",
        )
        if active_ine and active_ine.points
        else f'<p class="kpi-meta" data-i18n="no_data">{escape(ui["no_data"])}</p>'
    )

    ch3_details_html = ""
    if has_ine_ict and ine_ict and ine_ict.points:
        ch3_details_html = _render_cno_breakdown_details(
            summary_key="details_ch3_ict",
            ui=ui,
            lang=active_lang,
            total_points=ine_ict.points,
            cno27_points=curated.ine_ict_cno27_quarterly.points
            if curated.ine_ict_cno27_quarterly
            else (),
            cno38_points=curated.ine_ict_cno38_quarterly.points
            if curated.ine_ict_cno38_quarterly
            else (),
            decimals=1,
            suffix="k",
        )
    elif ine_sec and ine_sec.points:
        ch3_rows = "".join(
            f'<tr><td class="mono">{escape(pt.period)}</td>'
            f'<td class="num">{escape(_fmt(pt.value, 1) + ("*" if pt.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""))}</td>'
            f'<td class="mono">{escape(pt.unit)}</td>'
            f"<td>{_status_pill_html(pt.status, lang=active_lang)}</td></tr>"
            for pt in ine_sec.points
        )
        ch3_details_html = (
            f'<details class="data-details">'
            f'<summary data-i18n="details_ch3">{escape(ui["details_ch3"])}</summary>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr>'
            f'<th data-i18n="col_period">{escape(ui["col_period"])}</th>'
            f'<th class="num" data-i18n="col_value">{escape(ui["col_value"])}</th>'
            f'<th data-i18n="col_unit">{escape(ui["col_unit"])}</th>'
            f'<th data-i18n="col_status">{escape(ui["col_status"])}</th>'
            f"</tr></thead><tbody>{ch3_rows}</tbody></table></div></details>"
        )

    sepe_annual_parts: list[str] = []
    if curated.sepe_cno_unemployment is not None:
        sepe_annual_parts.append(
            _render_sepe_annual_block(
                curated.sepe_cno_unemployment,
                heading_key="ch4_unemp_heading",
                details_key="details_ch4_unemp",
                ui=ui,
                lang=active_lang,
                accent_var="var(--accent-es)",
            )
        )
    if curated.sepe_cno_contracts is not None:
        sepe_annual_parts.append(
            _render_sepe_annual_block(
                curated.sepe_cno_contracts,
                heading_key="ch4_contracts_heading",
                details_key="details_ch4_contracts",
                ui=ui,
                lang=active_lang,
                accent_var="var(--accent-eu)",
            )
        )
    sepe_summaries = (*curated.sepe_cno_summaries, *curated.sepe_cnae_summaries)
    sepe_monthly_html = "".join(_render_sepe_monthly_block(s, ui=ui) for s in sepe_summaries)
    ch3_glossary_html = _render_cno_glossary_html(ui) if has_ine_ict else ""
    ch4_glossary_html = (
        _render_cno_glossary_html(ui)
        if (not has_ine_ict and (curated.sepe_cno_unemployment or curated.sepe_cno_contracts))
        else ""
    )

    if sepe_annual_parts or sepe_monthly_html:
        note_html = (
            f'<p class="chart-note" data-i18n="ch4_ict_note">{escape(ui["ch4_ict_note"])}</p>'
            if sepe_annual_parts
            else ""
        )
        sepe_blocks = ch4_glossary_html + note_html + "".join(sepe_annual_parts) + sepe_monthly_html
        sepe_sources = (
            format_provenance_html(sepe_entries[-1], lang=active_lang)
            + (
                f'<p class="kpi-meta">{escape(ui["sepe_snapshots_note"].format(count=len(sepe_entries)))}</p>'
                if len(sepe_entries) > 1
                else ""
            )
            if sepe_entries
            else ""
        )
    else:
        sepe_blocks = f'<p class="kpi-meta" data-i18n="ch4_empty">{escape(ui["ch4_empty"])}</p>'
        sepe_sources = ""

    prov_rows = "".join(
        "<tr>"
        f'<td class="mono">{escape(entry.source.value.upper())}</td>'
        f'<td class="mono wrap-cell">{escape(entry.dataset_id)}</td>'
        f'<td class="mono wrap-cell">{escape(entry.taxonomy.value)}</td>'
        f"<td>{escape(entry.retrieved_at.strftime('%Y-%m-%d %H:%M'))}</td>"
        f'<td class="mono">{escape(entry.sha256[:16])}</td>'
        f"<td>{format_official_link_html(entry, lang=active_lang)}</td>"
        "</tr>"
        for entry in curated.manifest.entries
    )

    script_js = render_story_script(catalog, active_lang)
    edition_date = curated.manifest.generated_at.strftime("%Y-%m-%d UTC")

    return f"""<!DOCTYPE html>
<html lang="{active_lang}" data-theme="light" data-font-scale="md">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title data-i18n="hero_title">{escape(ui["hero_title"])}</title>
  <link rel="icon" type="image/svg+xml" href="{SIM_FAVICON_DATA_URI}">
  <style>{SIM_CSS_STYLES}</style>
</head>
<body>
  <a class="skip-link" href="#main-content" data-i18n="skip_main">{escape(ui["skip_main"])}</a>
  <header class="toolbar" role="banner">
    <div class="toolbar-inner">
      <div class="brand" data-i18n="brand">{escape(ui["brand"])}</div>
      <nav class="controls" aria-label="Report display controls">
        <div class="btn-group" role="group" aria-label="Language">
          <button type="button" class="btn" id="btn-lang-en" aria-pressed="{"true" if active_lang == "en" else "false"}">EN</button>
          <button type="button" class="btn" id="btn-lang-es" aria-pressed="{"true" if active_lang == "es" else "false"}">ES</button>
        </div>
        <div class="btn-group" role="group" aria-label="Theme">
          <button type="button" class="btn" id="btn-theme-light" aria-pressed="true" data-i18n="btn_light">{escape(ui["btn_light"])}</button>
          <button type="button" class="btn" id="btn-theme-dark" aria-pressed="false" data-i18n="btn_dark">{escape(ui["btn_dark"])}</button>
          <button type="button" class="btn" id="btn-theme-hc" aria-pressed="false" data-i18n="btn_hc">{escape(ui["btn_hc"])}</button>
        </div>
        <div class="btn-group" role="group" aria-label="Font size">
          <button type="button" class="btn" id="btn-font-dec" aria-label="Decrease font size">A-</button>
          <button type="button" class="btn" id="btn-font-inc" aria-label="Increase font size">A+</button>
        </div>
        <button type="button" class="btn btn-standalone" id="btn-print" data-i18n="btn_print">{escape(ui["btn_print"])}</button>
      </nav>
    </div>
  </header>

  <div id="a11y-live" class="sr-only" aria-live="polite" aria-atomic="true"></div>
  <main id="main-content" role="main">
    <nav class="chapter-nav" aria-label="Report chapters">
      <a class="nav-pill" href="#ch1-heading" data-i18n="nav_ch1">{escape(ui["nav_ch1"])}</a>
      <a class="nav-pill" href="#ch2-heading" data-i18n="nav_ch2">{escape(ui["nav_ch2"])}</a>
      <a class="nav-pill" href="#ch3-heading" data-i18n="{nav_ch3_key}">{escape(ui[nav_ch3_key])}</a>
      <a class="nav-pill" href="#ch4-heading" data-i18n="{nav_ch4_key}">{escape(ui[nav_ch4_key])}</a>
      <a class="nav-pill" href="#ch5-heading" data-i18n="nav_ch5">{escape(ui["nav_ch5"])}</a>
    </nav>

    <article class="hero">
      <div class="masthead-meta">
        <span class="hero-eyebrow" data-i18n="hero_eyebrow">{escape(ui["hero_eyebrow"])}</span>
        <span class="edition"><span data-i18n="edition_label">{escape(ui["edition_label"])}</span> · {escape(edition_date)}</span>
      </div>
      <h1 data-i18n="hero_title">{escape(ui["hero_title"])}</h1>
      <p class="hero-deck" data-i18n="hero_subtitle">{escape(ui["hero_subtitle"])}</p>
      <div class="kpi-grid">
        <div class="kpi-card kpi-es">
          <div class="kpi-label" data-i18n="kpi_es_ict">{escape(ui["kpi_es_ict"])}</div>
          <div class="kpi-value">{escape(es_kpi_val)}</div>
          <div class="kpi-meta">{escape(es_kpi_meta)}</div>
        </div>
        <div class="kpi-card kpi-eu">
          <div class="kpi-label" data-i18n="kpi_eu_gap">{escape(ui["kpi_eu_gap"])}</div>
          <div class="kpi-value">{escape(gap_kpi)}</div>
          <div class="kpi-meta">{escape(f"EU-27: {_fmt(ict_eu.latest_value, 1, '%')}" if ict_eu else "—")}</div>
        </div>
        <div class="kpi-card kpi-rank">
          <div class="kpi-label" data-i18n="kpi_eu_rank">{escape(ui["kpi_eu_rank"])}</div>
          <div class="kpi-value">{escape(rank_kpi)}</div>
          <div class="kpi-meta">{escape(f"{ui['meta_year_prefix']} {ict_rank.year}" if ict_rank and ict_rank.year else "—")}</div>
        </div>
        <div class="kpi-card kpi-ine">
          <div class="kpi-label" data-i18n="{ine_kpi_key}">{escape(ui[ine_kpi_key])}</div>
          <div class="kpi-value">{escape(ine_kpi)}</div>
          <div class="kpi-meta">{escape(ine_meta_txt)}</div>
        </div>
        {sepe_kpi_card_html}
      </div>
    </article>

    <section class="chapter" aria-labelledby="ch1-heading">
      <div class="chapter-header">
        <div class="chapter-title-wrap">
          <div class="chapter-kicker" data-i18n="ch1_kicker">{escape(ui["ch1_kicker"])}</div>
          <h2 id="ch1-heading" data-i18n="ch1_title">{escape(ui["ch1_title"])}</h2>
        </div>
        <span class="badge badge-isco" data-i18n="ch1_badge">{escape(ui["ch1_badge"])}</span>
      </div>
      <p class="takeaway" data-i18n="ch1_takeaway">{escape(ui["ch1_takeaway"])}</p>
      <div class="chart-wrap">{ch1_svg}</div>
      <div class="legend">
        <span><i class="legend-swatch" style="background:var(--accent-es)"></i><span data-i18n="legend_es">{escape(ui["legend_es"])}</span></span>
        <span><i class="legend-swatch" style="background:var(--accent-eu)"></i><span data-i18n="legend_eu">{escape(ui["legend_eu"])}</span></span>
        <span><i class="legend-swatch legend-hollow"></i><span data-i18n="legend_prov">{escape(ui["legend_prov"])}</span></span>
      </div>
      <p class="chart-note" data-i18n="ch1_note">{escape(ui["ch1_note"])}</p>
      {ch1_details_html}
      {format_provenance_html(euro_ict_meta, lang=active_lang)}
    </section>

    <section class="chapter" aria-labelledby="ch2-heading">
      <div class="chapter-header">
        <div class="chapter-title-wrap">
          <div class="chapter-kicker" data-i18n="ch2_kicker">{escape(ui["ch2_kicker"])}</div>
          <h2 id="ch2-heading" data-i18n="ch2_title">{escape(ui["ch2_title"])}</h2>
        </div>
        <span class="badge badge-isco" data-i18n="ch2_badge">{escape(ui["ch2_badge"])}</span>
      </div>
      <p class="takeaway" data-i18n="ch2_takeaway">{escape(ui["ch2_takeaway"])}</p>
      <div class="chart-wrap">{ch2_svg}</div>
      <div class="table-wrap"><table class="data-table">
        <thead>
          <tr>
            <th data-i18n="col_geo">{escape(ui["col_geo"])}</th>
            <th class="num" data-i18n="col_value">{escape(ui["col_value"])}</th>
            <th class="num" data-i18n="col_gap_es">{escape(ui["col_gap_es"])}</th>
            <th class="num" data-i18n="col_gap_eu">{escape(ui["col_gap_eu"])}</th>
            <th class="num" data-i18n="col_rank">{escape(ui["col_rank"])}</th>
            <th data-i18n="col_status">{escape(ui["col_status"])}</th>
          </tr>
        </thead>
        <tbody>{peer_rows_html}</tbody>
      </table></div>
      <p class="chart-note" data-i18n="ch2_note">{escape(ui["ch2_note"])}</p>
      {format_provenance_html(euro_ict_meta, lang=active_lang)}
    </section>

    <section class="chapter" aria-labelledby="ch3-heading">
      <div class="chapter-header">
        <div class="chapter-title-wrap">
          <div class="chapter-kicker" data-i18n="ch3_kicker">{escape(ui["ch3_kicker"])}</div>
          <h2 id="ch3-heading" data-i18n="{ch3_title_key}">{escape(ui[ch3_title_key])}</h2>
        </div>
        <span class="{ch3_badge_cls}" data-i18n="{ch3_badge_key}">{escape(ui[ch3_badge_key])}</span>
      </div>
      <p class="takeaway" data-i18n="ch3_takeaway">{escape(ui["ch3_takeaway"])}</p>
      <div class="chart-wrap">{ch3_svg}</div>
      <p class="chart-note" data-i18n="{ch3_note_key}">{escape(ui[ch3_note_key])}</p>
      {ch3_glossary_html}
      {ch3_details_html}
      {format_provenance_html(ine_meta, lang=active_lang)}
      {"" if has_ine_ict else format_provenance_html(euro_sec_meta, lang=active_lang)}
    </section>

    <section class="chapter" aria-labelledby="ch4-heading">
      <div class="chapter-header">
        <div class="chapter-title-wrap">
          <div class="chapter-kicker" data-i18n="ch4_kicker">{escape(ui["ch4_kicker"])}</div>
          <h2 id="ch4-heading" data-i18n="ch4_title">{escape(ui["ch4_title"])}</h2>
        </div>
        <span class="badge badge-isco" data-i18n="ch4_badge">{escape(ui["ch4_badge"])}</span>
      </div>
      <p class="takeaway" data-i18n="ch4_takeaway">{escape(ui["ch4_takeaway"])}</p>
      {sepe_blocks}
      {sepe_sources}
    </section>

    <section class="chapter" aria-labelledby="ch5-heading">
      <div class="chapter-header">
        <div class="chapter-title-wrap">
          <div class="chapter-kicker" data-i18n="ch5_kicker">{escape(ui["ch5_kicker"])}</div>
          <h2 id="ch5-heading" data-i18n="ch5_title">{escape(ui["ch5_title"])}</h2>
        </div>
      </div>
      <p class="chart-note" data-i18n="ch5_intro">{escape(ui["ch5_intro"])}</p>
      <div class="table-wrap"><table class="data-table">
        <thead>
          <tr>
            <th data-i18n="col_source">{escape(ui["col_source"])}</th>
            <th data-i18n="col_dataset">{escape(ui["col_dataset"])}</th>
            <th data-i18n="col_taxonomy">{escape(ui["col_taxonomy"])}</th>
            <th data-i18n="col_date">{escape(ui["col_date"])}</th>
            <th data-i18n="col_sha">{escape(ui["col_sha"])}</th>
            <th data-i18n="col_link">{escape(ui["col_link"])}</th>
          </tr>
        </thead>
        <tbody>{prov_rows}</tbody>
      </table></div>
    </section>
  </main>

  <footer role="contentinfo">
    <p data-i18n="footer_text">{escape(ui["footer_text"])}</p>
    <p class="mono">SHA-256 · {len(curated.manifest.entries)} snapshot(s) · {escape(edition_date)}</p>
  </footer>
  <script>{script_js}</script>
</body>
</html>
"""
