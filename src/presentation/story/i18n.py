"""Bilingual EN/ES localization dictionary for the single-page HTML storytelling report."""

from __future__ import annotations


def build_story_i18n(version: str) -> dict[str, dict[str, str]]:
    """Build synchronized EN and ES copy dicts for the HTML report."""
    return {
        "en": {
            "skip_main": "Skip to main content",
            "brand": f"Spanish IT Market · sim v{version}",
            "edition_label": "Spain · European Union · Verified Official Series",
            "btn_light": "Paper",
            "btn_dark": "Night",
            "btn_hc": "High Contrast",
            "btn_print": "Print / PDF",
            "hero_eyebrow": "Labour Market Dossier · 5-Year Review",
            "hero_title": "Spain's IT Labour Market Against Europe",
            "hero_subtitle": (
                "An auditable five-year record built solely from unaltered official releases by "
                "INE, SEPE, and Eurostat. Occupation-based ICT counts (ISCO-08 / CNO-11) and "
                "sector-based figures (NACE Rev.2 / CNAE-09) remain strictly separated."
            ),
            "kpi_es_ict": "Spain ICT Specialists",
            "kpi_eu_gap": "Gap vs. EU-27 Average",
            "kpi_eu_rank": "Spain EU-27 Ranking",
            "kpi_ine_sector": "INE EPA Section J",
            "kpi_ine_ict": "INE EPA ICT Jobs (CNO 27+38)",
            "kpi_sepe_unemp": "SEPE ICT Unemp. (CNO 27+38)",
            "kpi_women_ict": "Women in ICT (ES)",
            "gender_kicker": "Section 04B · Gender Balance",
            "gender_title": "Gender Gap in ICT Specialists — Spain vs. EU-27",
            "gender_badge": "ICT Occupations · All Sectors (ISCO-08)",
            "gender_takeaway": "Share of women among ICT specialists across all industries benchmarked against the EU-27 average.",
            "gender_note": (
                "Measures female representation inside ICT occupations (ISCO-08 / CNO-11 27+38) "
                "across all industries. Hollow markers denote provisional periods excluded from "
                "full-year YoY% deltas."
            ),
            "gender_ine_note": "Latest INE EPA 65134 quarterly female share (CNO-11 27+38): {value}% ({period}).",
            "nav_gender": "04B · Gender Gap",
            "details_gender": "View underlying Spain vs. EU-27 female ICT share table",
            "cost_kicker": "Section 04C · IT Sector Labour Costs",
            "cost_title": "IT Sector Hourly Labour Costs — Spain vs. EU-27 (Section J)",
            "cost_badge": "IT Sector Enterprises (NACE J / CNAE-09)",
            "cost_takeaway": "Nominal hourly total labour cost in Information & Communication enterprises compared against the EU-27 average.",
            "cost_note": (
                "Nominal EUR/hour (not PPS-adjusted) covering all staff inside NACE Rev.2 / "
                "CNAE-09 Section J enterprises (strictly separated from CNO-11 / ISCO-08 "
                "ICT-occupation counts)."
            ),
            "cost_etcl_note": "Latest INE ETCL 6036 quarterly effective hourly cost (Section J, {period}): total {total} €/h · wages {wage} €/h.",
            "nav_cost": "04C · Labour Costs",
            "details_cost": "View underlying Spain vs. EU-27 hourly labour cost table",
            "ch1_kicker": "Section 01 · Five-Year Trajectory",
            "ch1_title": "ICT Specialists Across All Industries — Spain vs. EU-27",
            "ch1_badge": "ICT Occupations · All Sectors (ISCO-08)",
            "ch1_takeaway": "Spain's share of ICT specialists across all industries is benchmarked annually against the EU-27 aggregate.",
            "ch1_note": (
                "Hollow markers denote provisional or incomplete periods excluded from full-year "
                "YoY% deltas."
            ),
            "ch2_kicker": "Section 02 · Peer Standing",
            "ch2_title": "European Benchmark — Curated Peers & EU-27 Rank",
            "ch2_badge": "ICT Occupations · All Sectors (ISCO-08)",
            "ch2_takeaway": "Spain is ranked strictly among all 27 EU member states, excluding the EU27_2020 aggregate.",
            "ch2_note": (
                "Exact ranking is computed strictly across the 27 EU member states (excluding "
                "the EU27_2020 aggregate)."
            ),
            "ch3_kicker": "Section 03 · National Workforce",
            "ch3_title": "IT Sector Employment — INE EPA Quarterly & Eurostat Section J",
            "ch3_badge": "IT Sector Enterprises (NACE J / CNAE 62–63)",
            "ch3_takeaway": "Quarterly national employment counts inside Information & Communication enterprises.",
            "ch3_note": (
                "Measures employment inside Information & Communication enterprises (Section J), "
                "distinct from ICT specialists employed in banks, retail, or industry."
            ),
            "ch3_ict_title": "ICT Occupations Across All Sectors — INE EPA Quarterly (CNO-11 27+38)",
            "ch3_ict_badge": "ICT Occupations · All Sectors (CNO-11 27 & 38)",
            "ch3_ict_note": (
                "Combines CNO-11 subgroup 27 (ICT Professionals) and subgroup 38 (ICT Technicians) "
                "across ALL economic sectors in Spain (EPA table 65134)."
            ),
            "ch4_kicker": "Section 04 · Unemployment & Hiring",
            "ch4_title": "Registered Unemployment & Hiring — SEPE Datos del Paro",
            "ch4_badge": "SEPE · ICT Occupations (CNO-11 27 & 38)",
            "ch4_takeaway": "Official SEPE records separate complete December closures from partial year-to-date releases.",
            "ch4_unemp_heading": "Registered Unemployment — ICT Occupations (CNO-11 27+38, all sectors)",
            "ch4_contracts_heading": "Registered Contracts (Annual Cumulative) — ICT Occupations (CNO-11 27+38)",
            "sepe_title_cno_unemp": "Registered Unemployment — ICT Occupations (CNO-11, Monthly)",
            "sepe_title_cno_contracts": "Registered Contracts — ICT Occupations (CNO-11, Monthly)",
            "sepe_title_cnae_unemp": "Registered Unemployment — IT Sector (CNAE-09 62–63, Monthly)",
            "sepe_title_cnae_contracts": "Registered Contracts — IT Sector (CNAE-09 62–63, Monthly)",
            "ch4_ict_note": (
                "Solid bars show complete official December snapshots (Sheet 1.3 PARADOS / "
                "Sheet 2.3A TOTAL). Diagonal-hatched amber bars show the latest incomplete YTD "
                "month and are excluded from full-year YoY% and CAGR%."
            ),
            "legend_bar_final": "Complete year (Dec)",
            "legend_bar_partial": "Partial year YTD (excluded from YoY / CAGR)",
            "sepe_snapshots_note": "{count} SEPE snapshot file(s) verified individually in Chapter 5.",
            "meta_year_prefix": "Year",
            "ch4_empty": (
                "No SEPE Datos del Paro snapshot was loaded in .input/sepe/. Place official "
                "SEPE CSV/XLSX/XLS files or pass --sepe-url to populate this chapter."
            ),
            "ch5_kicker": "Section 05 · Verification & Audit Trail",
            "ch5_title": "Provenance & SHA-256 Verification Appendix",
            "ch5_intro": (
                "Every figure, chart point, and table cell in this report maps back to an "
                "unaltered official payload recorded in .input/manifest.json."
            ),
            "col_source": "Source",
            "col_dataset": "Dataset",
            "col_taxonomy": "Taxonomy",
            "col_date": "UTC Date",
            "col_sha": "SHA-256",
            "col_link": "Official Link",
            "col_geo": "Country / Geo",
            "col_value": "Value",
            "col_gap_es": "Gap vs. ES",
            "col_gap_eu": "Gap vs. EU-27",
            "col_rank": "EU-27 Rank",
            "col_status": "Status",
            "legend_es": "Spain (ES)",
            "legend_eu": "EU-27 (EU27_2020)",
            "legend_prov": "Provisional / Incomplete",
            "no_data": "No data available for this indicator in the current .input/ snapshot.",
            "nav_ch1": "01 · ICT Specialists",
            "nav_ch2": "02 · EU Benchmark",
            "nav_ch3": "03 · IT Sector",
            "nav_ch3_ict": "03 · ICT Jobs (INE)",
            "nav_ch4": "04 · SEPE",
            "nav_ch4_ict": "04 · SEPE Paro & Hiring",
            "nav_ch5": "05 · Provenance",
            "details_ch1": "View underlying 5-year Spain vs. EU-27 data table",
            "details_ch3": "View underlying INE EPA quarterly data table",
            "details_ch3_ict": "View INE EPA CNO-11 27 & 38 quarterly breakdown",
            "details_ch4_unemp": "View SEPE 5-year ICT unemployment breakdown (CNO 27 & 38)",
            "details_ch4_contracts": "View SEPE 5-year ICT contracts breakdown (CNO 27 & 38)",
            "col_cno27": "CNO-11 27 (Prof.)",
            "col_cno38": "CNO-11 38 (Tech.)",
            "col_total_tic": "Total ICT (27+38)",
            "cno27_code": "CNO-11 27 · ISCO-08 25",
            "cno27_title": "ICT Professionals",
            "cno27_desc": (
                "Higher-level ICT roles across all sectors: software & systems analysts, "
                "software/web/multimedia developers (271), and database, network & systems "
                "specialists (272)."
            ),
            "cno38_code": "CNO-11 38 · ISCO-08 35",
            "cno38_title": "ICT Technicians",
            "cno38_desc": (
                "Technical & support ICT roles across all sectors: IT operations & user support "
                "technicians (381), computer programming technicians (382), and "
                "audiovisual/broadcasting/telecom technicians (383)."
            ),
            "col_period": "Period",
            "col_es_val": "Spain (ES)",
            "col_eu_val": "EU-27",
            "col_unit": "Unit",
            "announce_lang": "Report language switched to English.",
            "announce_theme": "Display theme updated to {theme}.",
            "announce_font": "Font scale set to {scale}.",
            "footer_text": (
                f"Generated offline by Spanish IT Market (sim v{version}) with zero external "
                "CDN dependencies."
            ),
        },
        "es": {
            "skip_main": "Saltar al contenido principal",
            "brand": f"Mercado TI Español · sim v{version}",
            "edition_label": "España · Unión Europea · Series Oficiales Verificadas",
            "btn_light": "Papel",
            "btn_dark": "Noche",
            "btn_hc": "Alto contraste",
            "btn_print": "Imprimir / PDF",
            "hero_eyebrow": "Dossier del Mercado Laboral · Serie 5 Años",
            "hero_title": "El mercado laboral TI en España frente a Europa",
            "hero_subtitle": (
                "Registro auditable de cinco años basado únicamente en publicaciones oficiales "
                "inalteradas de INE, SEPE y Eurostat. Los datos por ocupación (ISCO-08 / CNO-11) "
                "y por sector (NACE Rev.2 / CNAE-09) se mantienen estrictamente separados."
            ),
            "kpi_es_ict": "Especialistas TIC España",
            "kpi_eu_gap": "Brecha vs. Media UE-27",
            "kpi_eu_rank": "Posición España UE-27",
            "kpi_ine_sector": "INE EPA Sección J",
            "kpi_ine_ict": "Empleos TIC INE EPA (CNO 27+38)",
            "kpi_sepe_unemp": "Paro TIC SEPE (CNO 27+38)",
            "kpi_women_ict": "Mujeres en TIC (ES)",
            "gender_kicker": "Sección 04B · Brecha de género",
            "gender_title": "Brecha de género en especialistas TIC — España vs. UE-27",
            "gender_badge": "Ocupaciones TIC · Todos los sectores (ISCO-08)",
            "gender_takeaway": "Peso de las mujeres entre los especialistas TIC en todos los sectores frente a la media UE-27.",
            "gender_note": (
                "Mide la representación femenina en ocupaciones TIC (ISCO-08 / CNO-11 27+38) "
                "en todos los sectores. Los marcadores huecos indican periodos provisionales "
                "excluidos de las variaciones interanuales completas."
            ),
            "gender_ine_note": "Última cuota femenina trimestral INE EPA 65134 (CNO-11 27+38): {value}% ({period}).",
            "nav_gender": "04B · Brecha de género",
            "details_gender": "Ver tabla España vs. UE-27 de cuota femenina TIC",
            "cost_kicker": "Sección 04C · Costes laborales Sector TI",
            "cost_title": "Coste laboral por hora en el Sector TI — España vs. UE-27 (Sección J)",
            "cost_badge": "Empresas del Sector TI (NACE J / CNAE-09)",
            "cost_takeaway": "Coste laboral total nominal por hora en empresas de Información y Comunicaciones frente a la media UE-27.",
            "cost_note": (
                "Valores nominales en EUR/hora (sin ajuste PPA) sobre todo el personal de "
                "empresas de la Sección J NACE Rev.2 / CNAE-09 (estrictamente separados de "
                "los recuentos ocupacionales CNO-11 / ISCO-08)."
            ),
            "cost_etcl_note": "Último coste efectivo trimestral INE ETCL 6036 (Sección J, {period}): total {total} €/h · salarial {wage} €/h.",
            "nav_cost": "04C · Costes laborales",
            "details_cost": "Ver tabla España vs. UE-27 de coste laboral por hora",
            "ch1_kicker": "Sección 01 · Evolución en cinco años",
            "ch1_title": "Especialistas TIC en todos los sectores — España vs. UE-27",
            "ch1_badge": "Ocupaciones TIC · Todos los sectores (ISCO-08)",
            "ch1_takeaway": "El peso de los especialistas TIC en todos los sectores en España se compara anualmente con la media UE-27.",
            "ch1_note": (
                "Los marcadores huecos indican periodos provisionales o incompletos excluidos "
                "de las variaciones interanuales completas."
            ),
            "ch2_kicker": "Sección 02 · Posición europea",
            "ch2_title": "Comparativa europea — Países pares y ranking UE-27",
            "ch2_badge": "Ocupaciones TIC · Todos los sectores (ISCO-08)",
            "ch2_takeaway": "España se posiciona únicamente entre los 27 Estados miembros de la UE, excluyendo el agregado EU27_2020.",
            "ch2_note": (
                "El ranking exacto se calcula únicamente entre los 27 Estados miembros de la UE "
                "(excluyendo el agregado EU27_2020)."
            ),
            "ch3_kicker": "Sección 03 · Empleo nacional",
            "ch3_title": "Empleo en el Sector TI — INE EPA trimestral y Eurostat Sección J",
            "ch3_badge": "Empresas del Sector TI (NACE J / CNAE 62–63)",
            "ch3_takeaway": "Evolución trimestral del empleo en empresas de Información y Comunicaciones.",
            "ch3_note": (
                "Mide el empleo dentro de empresas de Información y Comunicaciones (Sección J), "
                "diferente de los especialistas TIC en banca, comercio o industria."
            ),
            "ch3_ict_title": "Empleos TIC en cualquier sector — INE EPA trimestral (CNO-11 27+38)",
            "ch3_ict_badge": "Ocupaciones TIC · Todos los sectores (CNO-11 27 y 38)",
            "ch3_ict_note": (
                "Combina el subgrupo CNO-11 27 (Profesionales de TI) y el 38 (Técnicos TIC) "
                "en TODOS los sectores económicos de España (tabla EPA 65134)."
            ),
            "ch4_kicker": "Sección 04 · Paro y contratación",
            "ch4_title": "Paro registrado y contratación — SEPE Datos del Paro",
            "ch4_badge": "SEPE · Ocupaciones TIC (CNO-11 27 y 38)",
            "ch4_takeaway": "Los registros oficiales del SEPE separan los cierres completos de diciembre de los avances acumulados parciales.",
            "ch4_unemp_heading": "Paro Registrado — Ocupaciones TIC (CNO-11 27+38, todos los sectores)",
            "ch4_contracts_heading": "Contratos Registrados (Acum. anual) — Ocupaciones TIC (CNO-11 27+38)",
            "sepe_title_cno_unemp": "Paro Registrado — Ocupaciones TIC (CNO-11, mensual)",
            "sepe_title_cno_contracts": "Contratos Registrados — Ocupaciones TIC (CNO-11, mensual)",
            "sepe_title_cnae_unemp": "Paro Registrado — Sector TI (CNAE-09 62–63, mensual)",
            "sepe_title_cnae_contracts": "Contratos Registrados — Sector TI (CNAE-09 62–63, mensual)",
            "ch4_ict_note": (
                "Las barras sólidas muestran cierres oficiales completos de diciembre (Hoja 1.3 "
                "PARADOS / Hoja 2.3A TOTAL). Las barras rayadas en ámbar indican el último mes "
                "acumulado incompleto y se excluyen de la variación interanual y la CAGR."
            ),
            "legend_bar_final": "Año completo (dic.)",
            "legend_bar_partial": "Año parcial acumulado (excluido de YoY / CAGR)",
            "sepe_snapshots_note": "{count} archivo(s) del SEPE verificados individualmente en el Capítulo 5.",
            "meta_year_prefix": "Año",
            "ch4_empty": (
                "No se cargó ninguna captura de SEPE en .input/sepe/. Añada ficheros oficiales "
                "CSV/XLSX/XLS del SEPE o use --sepe-url para completar este capítulo."
            ),
            "ch5_kicker": "Sección 05 · Verificación y trazabilidad",
            "ch5_title": "Apéndice de procedencia y verificación SHA-256",
            "ch5_intro": (
                "Cada cifra, punto de gráfico y celda de tabla procede de una descarga oficial "
                "inalterada registrada en .input/manifest.json."
            ),
            "col_source": "Fuente",
            "col_dataset": "Conjunto",
            "col_taxonomy": "Taxonomía",
            "col_date": "Fecha UTC",
            "col_sha": "SHA-256",
            "col_link": "Enlace oficial",
            "col_geo": "País / Geo",
            "col_value": "Valor",
            "col_gap_es": "Dif. vs. ES",
            "col_gap_eu": "Dif. vs. UE-27",
            "col_rank": "Ranking UE-27",
            "col_status": "Estado",
            "legend_es": "España (ES)",
            "legend_eu": "UE-27 (EU27_2020)",
            "legend_prov": "Provisional / Incompleto",
            "no_data": "No hay datos disponibles para este indicador en .input/.",
            "nav_ch1": "01 · Especialistas TIC",
            "nav_ch2": "02 · Comparativa UE",
            "nav_ch3": "03 · Sector TI",
            "nav_ch3_ict": "03 · Empleos TIC (INE)",
            "nav_ch4": "04 · SEPE",
            "nav_ch4_ict": "04 · Paro y Contratos",
            "nav_ch5": "05 · Procedencia",
            "details_ch1": "Ver tabla de datos España vs. UE-27 (5 años)",
            "details_ch3": "Ver tabla de datos trimestrales INE EPA",
            "details_ch3_ict": "Ver desglose trimestral INE EPA CNO-11 27 y 38",
            "details_ch4_unemp": "Ver desglose 5 años de paro registrado TIC (CNO 27 y 38)",
            "details_ch4_contracts": "Ver desglose 5 años de contratos TIC (CNO 27 y 38)",
            "col_cno27": "CNO-11 27 (Prof.)",
            "col_cno38": "CNO-11 38 (Téc.)",
            "col_total_tic": "Total TIC (27+38)",
            "cno27_code": "CNO-11 27 · ISCO-08 25",
            "cno27_title": "Profesionales de las tecnologías de la información",
            "cno27_desc": (
                "Perfiles TI de nivel superior en cualquier sector: analistas y diseñadores de "
                "software y multimedia (271) y especialistas en bases de datos y redes "
                "informáticas (272)."
            ),
            "cno38_code": "CNO-11 38 · ISCO-08 35",
            "cno38_title": "Técnicos de las tecnologías de la información y las comunicaciones (TIC)",
            "cno38_desc": (
                "Perfiles técnicos y de soporte TIC en cualquier sector: técnicos en operaciones "
                "TI y asistencia al usuario (381), técnicos en programación informática (382) y "
                "técnicos audiovisuales y de telecomunicaciones (383)."
            ),
            "col_period": "Periodo",
            "col_es_val": "España (ES)",
            "col_eu_val": "UE-27",
            "col_unit": "Unidad",
            "announce_lang": "Idioma del informe cambiado a español.",
            "announce_theme": "Tema visual actualizado a {theme}.",
            "announce_font": "Escala de fuente ajustada a {scale}.",
            "footer_text": (
                f"Generado sin conexión por Mercado TI Español (sim v{version}) sin dependencias "
                "externas de CDN."
            ),
        },
    }
