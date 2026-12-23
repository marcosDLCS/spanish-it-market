"""Bilingual EN/ES localization dictionary for the single-page HTML storytelling report."""

from __future__ import annotations


def build_story_i18n(version: str) -> dict[str, dict[str, str]]:
    """Build synchronized EN and ES copy dicts for the HTML report."""
    return {
        "en": {
            "skip_main": "Skip to main content",
            "brand": f"Spanish IT Market (sim v{version})",
            "btn_light": "Light",
            "btn_dark": "Dark",
            "btn_hc": "High Contrast",
            "btn_print": "Print / PDF",
            "hero_title": "5-Year IT Labour Market: Spain vs. Europe",
            "hero_subtitle": (
                "Official, auditable analysis backed exclusively by unaltered snapshots from "
                "INE, SEPE (Datos del Paro), and Eurostat. ICT Specialists (ISCO-08 / CNO-11) "
                "and IT Sector (NACE Rev.2 / CNAE-09 Section J & 62–63) are kept strictly separate."
            ),
            "kpi_es_ict": "Spain ICT Specialists",
            "kpi_eu_gap": "Gap vs. EU-27 Average",
            "kpi_eu_rank": "Spain EU-27 Ranking",
            "kpi_ine_sector": "INE EPA Section J",
            "ch1_title": "1. ICT Specialists Across All Industries — Spain vs. EU-27",
            "ch1_badge": "TAXONOMY: ict_specialists_isco",
            "ch1_note": (
                "Hollow markers denote provisional or incomplete periods excluded from full-year "
                "YoY% deltas."
            ),
            "ch2_title": "2. European Benchmark — Curated Peers & EU-27 Rank",
            "ch2_badge": "TAXONOMY: ict_specialists_isco",
            "ch2_note": (
                "Exact ranking is computed strictly across the 27 EU member states (excluding "
                "the EU27_2020 aggregate)."
            ),
            "ch3_title": "3. IT Sector Employment — INE EPA Quarterly & Eurostat Section J",
            "ch3_badge": "TAXONOMY: it_sector_nace_j62",
            "ch3_note": (
                "Measures employment inside Information & Communication enterprises (Section J), "
                "distinct from ICT specialists employed in banks, retail, or industry."
            ),
            "ch4_title": "4. Registered Unemployment & Hiring — SEPE Datos del Paro",
            "ch4_badge": "SEPE: CNO-11 / CNAE-09",
            "ch4_empty": (
                "No SEPE Datos del Paro snapshot was loaded in .input/sepe/. Place official "
                "SEPE CSV/XLSX files or pass --sepe-url to populate this chapter."
            ),
            "ch5_title": "5. Provenance & SHA-256 Verification Appendix",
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
            "nav_ch1": "1. ICT Specialists",
            "nav_ch2": "2. EU Benchmark",
            "nav_ch3": "3. IT Sector",
            "nav_ch4": "4. SEPE",
            "nav_ch5": "5. Provenance",
            "details_ch1": "View underlying 5-year Spain vs. EU-27 data table",
            "details_ch3": "View underlying INE EPA quarterly data table",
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
            "brand": f"Mercado TI Español (sim v{version})",
            "btn_light": "Claro",
            "btn_dark": "Oscuro",
            "btn_hc": "Alto contraste",
            "btn_print": "Imprimir / PDF",
            "hero_title": "Mercado laboral TI en 5 años: España vs. Europa",
            "hero_subtitle": (
                "Análisis oficial y auditable respaldado exclusivamente por capturas intactas de "
                "INE, SEPE (Datos del Paro) y Eurostat. Especialistas TIC (ISCO-08 / CNO-11) y "
                "Sector TI (NACE Rev.2 / CNAE-09 Sección J y 62–63) se mantienen separados."
            ),
            "kpi_es_ict": "Especialistas TIC España",
            "kpi_eu_gap": "Brecha vs. Media UE-27",
            "kpi_eu_rank": "Posición España UE-27",
            "kpi_ine_sector": "INE EPA Sección J",
            "ch1_title": "1. Especialistas TIC en todos los sectores — España vs. UE-27",
            "ch1_badge": "TAXONOMÍA: ict_specialists_isco",
            "ch1_note": (
                "Los marcadores huecos indican periodos provisionales o incompletos excluidos "
                "de las variaciones interanuales completas."
            ),
            "ch2_title": "2. Comparativa europea — Países pares y ranking UE-27",
            "ch2_badge": "TAXONOMÍA: ict_specialists_isco",
            "ch2_note": (
                "El ranking exacto se calcula únicamente entre los 27 Estados miembros de la UE "
                "(excluyendo el agregado EU27_2020)."
            ),
            "ch3_title": "3. Empleo en el Sector TI — INE EPA trimestral y Eurostat Sección J",
            "ch3_badge": "TAXONOMÍA: it_sector_nace_j62",
            "ch3_note": (
                "Mide el empleo dentro de empresas de Información y Comunicaciones (Sección J), "
                "diferente de los especialistas TIC en banca, comercio o industria."
            ),
            "ch4_title": "4. Paro registrado y contratación — SEPE Datos del Paro",
            "ch4_badge": "SEPE: CNO-11 / CNAE-09",
            "ch4_empty": (
                "No se cargó ninguna captura de SEPE en .input/sepe/. Añada ficheros oficiales "
                "CSV/XLSX del SEPE o use --sepe-url para completar este capítulo."
            ),
            "ch5_title": "5. Apéndice de procedencia y verificación SHA-256",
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
            "nav_ch1": "1. Especialistas TIC",
            "nav_ch2": "2. Comparativa UE",
            "nav_ch3": "3. Sector TI",
            "nav_ch4": "4. SEPE",
            "nav_ch5": "5. Procedencia",
            "details_ch1": "Ver tabla de datos España vs. UE-27 (5 años)",
            "details_ch3": "Ver tabla de datos trimestrales INE EPA",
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
