"""Strictly data-backed bilingual EN/ES editorial takeaways for the HTML report."""

from __future__ import annotations

from src.curation.curator import CuratedDataset
from src.domain.sources import PeriodStatus
from src.presentation.views.common import format_signed


def build_editorial_takeaways(curated: CuratedDataset) -> dict[str, dict[str, str]]:
    """Derive 1-sentence, strictly data-backed EN & ES takeaways from curated official figures."""
    en: dict[str, str] = {}
    es: dict[str, str] = {}

    ict_es = curated.ict_share_spain
    ict_eu = curated.ict_share_eu27
    if ict_es and ict_es.latest_value is not None and ict_es.end_year is not None:
        valid_es = [p for p in ict_es.points if p.value is not None]
        first_es = valid_es[0] if valid_es else None
        delta_en = ""
        delta_es = ""
        if first_es is not None and first_es.value is not None and first_es.year != ict_es.end_year:
            diff = ict_es.latest_value - first_es.value
            delta_en = f", moving {format_signed(diff, 1, ' pp')} since {first_es.year}"
            delta_es = f" ({format_signed(diff, 1, ' pp')} desde {first_es.year})"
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
            f", {format_signed(ine_ict.latest_yoy_pct, 1, '%')} YoY"
            if ine_ict.latest_yoy_pct is not None
            else ""
        )
        yoy_es = (
            f", {format_signed(ine_ict.latest_yoy_pct, 1, '%')} interanual"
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

    su = curated.sepe_cno_unemployment
    sc = curated.sepe_cno_contracts
    if su and su.points:
        finals = [p for p in su.points if p.is_complete_for_yoy and p.value is not None]
        parts_en: list[str] = []
        parts_es: list[str] = []
        if len(finals) >= 2 and finals[0].value is not None and finals[-1].value is not None:
            yoy_en = f" (YoY {format_signed(su.yoy_pct, 1, '%')})" if su.yoy_pct is not None else ""
            yoy_es = (
                f" ({format_signed(su.yoy_pct, 1, '%')} interanual)"
                if su.yoy_pct is not None
                else ""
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

    # Gender gap (ICT specialists, ict_specialists_isco)
    gf_es = curated.ict_female_share_spain
    gf_eu = curated.ict_female_share_eu27
    gf_rank = curated.ict_female_share_ranking
    if gf_es and gf_es.latest_value is not None and gf_es.end_year is not None:
        gap_en = ""
        gap_es = ""
        if gf_eu and gf_eu.latest_value is not None:
            diff = gf_es.latest_value - gf_eu.latest_value
            rel_en = "above" if diff > 0 else ("below" if diff < 0 else "equal to")
            rel_es = (
                "por encima de" if diff > 0 else ("por debajo de" if diff < 0 else "en línea con")
            )
            gap_en = f", {abs(diff):.2f} pp {rel_en} the EU-27 average ({gf_eu.latest_value:.1f}%)"
            gap_es = f", {abs(diff):.2f} pp {rel_es} la media UE-27 ({gf_eu.latest_value:.1f}%)"
        rank_en = (
            f" (#{gf_rank.spain_rank} of {gf_rank.total_countries})"
            if gf_rank and gf_rank.spain_rank
            else ""
        )
        rank_es = (
            f" (#{gf_rank.spain_rank} de {gf_rank.total_countries})"
            if gf_rank and gf_rank.spain_rank
            else ""
        )
        en["gender_takeaway"] = (
            f"Women represented {gf_es.latest_value:.1f}% of ICT specialists in Spain in "
            f"{gf_es.end_year}{gap_en}{rank_en}."
        )
        es["gender_takeaway"] = (
            f"Las mujeres representaron el {gf_es.latest_value:.1f}% de los especialistas TIC en "
            f"España en {gf_es.end_year}{gap_es}{rank_es}."
        )

    # IT Sector labour costs (it_sector_nace_j62)
    lc_es = curated.sector_labour_cost_spain
    lc_eu = curated.sector_labour_cost_eu27
    lc_rank = curated.sector_labour_cost_ranking
    if lc_es and lc_es.latest_value is not None and lc_es.end_year is not None:
        gap_en = ""
        gap_es = ""
        if lc_eu and lc_eu.latest_value is not None:
            diff = lc_es.latest_value - lc_eu.latest_value
            rel_en = "above" if diff > 0 else ("below" if diff < 0 else "equal to")
            rel_es = (
                "por encima de" if diff > 0 else ("por debajo de" if diff < 0 else "en línea con")
            )
            gap_en = (
                f", {abs(diff):.1f} €/h {rel_en} the EU-27 average ({lc_eu.latest_value:.1f} €/h)"
            )
            gap_es = f", {abs(diff):.1f} €/h {rel_es} la media UE-27 ({lc_eu.latest_value:.1f} €/h)"
        rank_en = (
            f" (#{lc_rank.spain_rank} of {lc_rank.total_countries})"
            if lc_rank and lc_rank.spain_rank
            else ""
        )
        rank_es = (
            f" (#{lc_rank.spain_rank} de {lc_rank.total_countries})"
            if lc_rank and lc_rank.spain_rank
            else ""
        )
        en["cost_takeaway"] = (
            f"Nominal hourly labour cost in Spain's Section J averaged "
            f"{lc_es.latest_value:.1f} €/h in {lc_es.end_year}{gap_en}{rank_en}."
        )
        es["cost_takeaway"] = (
            f"El coste laboral nominal por hora en la Sección J española alcanzó "
            f"{lc_es.latest_value:.1f} €/h en {lc_es.end_year}{gap_es}{rank_es}."
        )

    return {"en": en, "es": es}
