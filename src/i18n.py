"""Internationalization (i18n) registry with strict EN/ES key parity for sim."""

from __future__ import annotations

from enum import StrEnum

from src.config import get_language


class I18nNamespace(StrEnum):
    """Domain namespaces for structured localization."""

    APP = "app"
    CLI = "cli"
    STATUS = "status"
    FETCH = "fetch"
    DOCTOR = "doctor"
    REPORT = "report"


STRUCTURED_TRANSLATIONS: dict[str, dict[str, dict[str, str]]] = {
    "en": {
        "app": {
            "title": "SPANISH IT MARKET (sim)",
            "subtitle": "5-year IT labour-market evolution in Spain vs. Europe (INE, SEPE, Eurostat)",
            "overview_heading": "OVERVIEW",
            "overview_text": (
                "Analyzes 5 years of IT labour-market evolution in Spain compared against the "
                "EU-27 average, peer economies, and full EU-27 ranking using official public "
                "datasets from INE, SEPE, and Eurostat."
            ),
        },
        "cli": {
            "available_commands": "AVAILABLE COMMANDS",
            "cmd_header": "Command",
            "desc_header": "Description",
            "cmd_fetch_desc": "Download official INE, SEPE, and Eurostat snapshots into .input/.",
            "cmd_doctor_desc": "Audit .input/ manifests, checksums, schemas, and period completeness.",
            "cmd_report_desc": "Render 80-column console summary and export single-page HTML report.",
            "cmd_config_desc": "Inspect or update persistent settings in .sim_config.json.",
            "cmd_clean_desc": "Remove generated files from .output/, .curated/, and optionally .input/.",
            "config_title": "CONFIGURATION (.sim_config.json)",
            "config_updated": "Configuration updated successfully.",
            "config_key_header": "Setting",
            "config_val_header": "Value",
            "clean_confirm": "Delete {count} file(s) across {targets}?",
            "clean_done": "Removed {count} file(s) from target directories.",
            "clean_none": "No files found to remove in target directories.",
            "clean_aborted": "Cleanup aborted by user.",
            "error_prefix": "Error:",
            "unexpected_error_prefix": "Unexpected error:",
            "version_label": "sim {version}",
        },
        "status": {
            "pending_fetch": "Ingestion pipeline is scheduled in task ARCH-2.",
            "pending_doctor": "Data integrity auditor (sim doctor) is scheduled in task FEAT-1.",
            "pending_report": "Console and HTML report renderer (sim report) is scheduled in task FEAT-2.",
        },
        "fetch": {
            "summary_title": "OFFICIAL DATA INGESTION SUMMARY",
            "col_source": "Source",
            "col_dataset": "Dataset",
            "col_scope": "Taxonomy",
            "col_points": "Pts",
            "col_sha": "SHA-256",
            "col_status": "Status",
            "manifest_written": "Manifest updated: {path} ({count} entries)",
            "status_ok": "OK",
            "status_skipped": "SKIP",
            "no_sepe_input": "No SEPE URL or local file found in .input/sepe/.",
        },
        "doctor": {
            "summary_title": "DATA INTEGRITY AUDIT",
            "col_source": "Source",
            "col_dataset": "Dataset",
            "col_sha": "SHA",
            "col_schema": "Schema",
            "col_age": "Age",
            "col_flags": "Prov/Inc",
            "col_status": "Status",
            "missing_sources": "Missing official source(s): {sources}",
            "all_ok": "All snapshots passed integrity and schema verification.",
            "failed": "Integrity audit failed. Fix reported errors or re-run 'sim fetch'.",
        },
        "report": {
            "summary_title": "SPANISH IT MARKET REPORT",
            "html_exported": "HTML report exported: {path}",
            "kpi_title": "SPANISH IT MARKET — 5-YEAR SUMMARY",
            "kpi_es_ict": "Spain ICT Specialists",
            "kpi_eu_gap": "Gap vs. EU-27",
            "kpi_eu_rank": "EU-27 Rank",
            "kpi_ine_sector": "IT Sector INE EPA (Sec. J)",
            "kpi_ine_ict": "INE EPA ICT Jobs (CNO 27+38)",
            "kpi_sepe_cno": "SEPE IT Unemp. (CNO-11)",
            "kpi_sepe_cno_unemp": "SEPE ICT Unemp. (CNO 27+38)",
            "kpi_sepe_cno_contracts": "SEPE ICT Contracts (CNO 27+38)",
            "kpi_sepe_cnae": "SEPE IT Sector (CNAE 62-63)",
            "bench_title": "ICT SPECIALISTS (ISCO-08) — EU BENCHMARK ({year})",
            "ine_title": "IT SECTOR (NACE/CNAE J) — INE EPA QUARTERLY",
            "ine_ict_title": "ICT OCCUPATIONS (CNO-11 27+38) — INE EPA QUARTERLY",
            "sepe_ict_unemp_title": "ICT UNEMPLOYMENT (CNO-11 27+38) — SEPE 5-YEAR",
            "sepe_ict_contracts_title": "ICT CONTRACTS (CNO-11 27+38) — SEPE 5-YEAR",
            "col_geo": "Geo",
            "col_value": "Value",
            "col_cno27": "CNO 27",
            "col_cno38": "CNO 38",
            "col_total": "Total",
            "cno27_legend": "CNO 27 (ICT Prof.): Software/systems analysts, devs, DB & network (ISCO 25).",
            "cno38_legend": "CNO 38 (ICT Tech.): IT ops, user support, prog. & telecom tech (ISCO 35).",
            "col_gap_es": "vs ES",
            "col_gap_eu": "vs EU-27",
            "col_rank": "Rank",
            "col_flag": "Flag",
            "col_period": "Period",
            "col_unit": "Unit",
            "col_status": "Status",
            "footnote_partial": "Provisional or incomplete period: excluded from full-year YoY deltas.",
            "prov_title": "SOURCES & PROVENANCE (SHA-256)",
            "prov_col_source": "Source",
            "prov_col_dataset": "Dataset",
            "prov_col_taxonomy": "Taxonomy",
            "prov_col_date": "UTC Date",
            "prov_label": "Source",
            "status_final": "final",
            "status_provisional": "provisional",
            "status_incomplete": "incomplete",
            "status_missing": "missing",
        },
    },
    "es": {
        "app": {
            "title": "MERCADO TI ESPAÑOL (sim)",
            "subtitle": "Evolución laboral TI en 5 años: España vs. Europa (INE, SEPE, Eurostat)",
            "overview_heading": "RESUMEN",
            "overview_text": (
                "Analiza 5 años de evolución del mercado laboral TI en España frente a la media "
                "UE-27, países pares y el ranking completo UE-27 utilizando exclusivamente datos "
                "oficiales de INE, SEPE y Eurostat."
            ),
        },
        "cli": {
            "available_commands": "COMANDOS DISPONIBLES",
            "cmd_header": "Comando",
            "desc_header": "Descripción",
            "cmd_fetch_desc": "Descargar datos oficiales de INE, SEPE y Eurostat en .input/.",
            "cmd_doctor_desc": "Auditar manifiestos, sumas SHA-256, esquemas y periodos en .input/.",
            "cmd_report_desc": "Mostrar resumen en consola (80 col.) y exportar informe HTML.",
            "cmd_config_desc": "Consultar o actualizar la configuración en .sim_config.json.",
            "cmd_clean_desc": "Eliminar archivos generados en .output/, .curated/ y opcionalmente .input/.",
            "config_title": "CONFIGURACIÓN (.sim_config.json)",
            "config_updated": "Configuración actualizada correctamente.",
            "config_key_header": "Ajuste",
            "config_val_header": "Valor",
            "clean_confirm": "¿Eliminar {count} archivo(s) de {targets}?",
            "clean_done": "Se eliminaron {count} archivo(s) de los directorios seleccionados.",
            "clean_none": "No se encontraron archivos para eliminar.",
            "clean_aborted": "Limpieza cancelada por el usuario.",
            "error_prefix": "Error:",
            "unexpected_error_prefix": "Error inesperado:",
            "version_label": "sim {version}",
        },
        "status": {
            "pending_fetch": "La ingesta de datos está planificada en la tarea ARCH-2.",
            "pending_doctor": "El auditor de integridad (sim doctor) está planificado en la tarea FEAT-1.",
            "pending_report": "El generador de informes (sim report) está planificado en la tarea FEAT-2.",
        },
        "fetch": {
            "summary_title": "RESUMEN DE INGESTA DE DATOS OFICIALES",
            "col_source": "Fuente",
            "col_dataset": "Conjunto",
            "col_scope": "Taxonomía",
            "col_points": "Pts",
            "col_sha": "SHA-256",
            "col_status": "Estado",
            "manifest_written": "Manifiesto actualizado: {path} ({count} entradas)",
            "status_ok": "OK",
            "status_skipped": "OMIT",
            "no_sepe_input": "No se indicó URL de SEPE ni hay archivos en .input/sepe/.",
        },
        "doctor": {
            "summary_title": "AUDITORÍA DE INTEGRIDAD DE DATOS",
            "col_source": "Fuente",
            "col_dataset": "Conjunto",
            "col_sha": "SHA",
            "col_schema": "Esquema",
            "col_age": "Edad",
            "col_flags": "Prov/Inc",
            "col_status": "Estado",
            "missing_sources": "Fuente(s) oficial(es) ausente(s): {sources}",
            "all_ok": "Todos los archivos superaron las verificaciones de integridad y esquema.",
            "failed": "La auditoría falló. Corrija los errores o ejecute 'sim fetch'.",
        },
        "report": {
            "summary_title": "INFORME MERCADO TI ESPAÑOL",
            "html_exported": "Informe HTML exportado: {path}",
            "kpi_title": "MERCADO TI ESPAÑOL — RESUMEN 5 AÑOS",
            "kpi_es_ict": "Especialistas TIC ES",
            "kpi_eu_gap": "Brecha vs. UE-27",
            "kpi_eu_rank": "Ranking UE-27",
            "kpi_ine_sector": "Sector TI INE EPA (Sec. J)",
            "kpi_ine_ict": "Empleos TIC INE EPA (CNO 27+38)",
            "kpi_sepe_cno": "SEPE Paro TI (CNO-11)",
            "kpi_sepe_cno_unemp": "SEPE Paro TIC (CNO 27+38)",
            "kpi_sepe_cno_contracts": "SEPE Contratos TIC (CNO 27+38)",
            "kpi_sepe_cnae": "SEPE Sector TI (CNAE 62-63)",
            "bench_title": "ESPECIALISTAS TIC (ISCO-08) — COMPARATIVA UE ({year})",
            "ine_title": "SECTOR TI (NACE/CNAE J) — INE EPA TRIMESTRAL",
            "ine_ict_title": "OCUPACIONES TIC (CNO-11 27+38) — INE EPA TRIMESTRAL",
            "sepe_ict_unemp_title": "PARO REGISTRADO TIC (CNO-11 27+38) — SEPE 5 AÑOS",
            "sepe_ict_contracts_title": "CONTRATOS TIC (CNO-11 27+38) — SEPE 5 AÑOS",
            "col_geo": "Geo",
            "col_value": "Valor",
            "col_cno27": "CNO 27",
            "col_cno38": "CNO 38",
            "col_total": "Total",
            "cno27_legend": "CNO 27 (Prof. TI): Analistas, devs software, BBDD y redes (ISCO 25).",
            "cno38_legend": "CNO 38 (Téc. TIC): Operaciones TI, soporte, prog. y telecom (ISCO 35).",
            "col_gap_es": "vs ES",
            "col_gap_eu": "vs UE-27",
            "col_rank": "Rank",
            "col_flag": "Est.",
            "col_period": "Periodo",
            "col_unit": "Unidad",
            "col_status": "Estado",
            "footnote_partial": "Provisional o incompleto: excluido de variaciones interanuales completas.",
            "prov_title": "FUENTES Y TRAZABILIDAD (SHA-256)",
            "prov_col_source": "Fuente",
            "prov_col_dataset": "Código",
            "prov_col_taxonomy": "Taxonomía",
            "prov_col_date": "Fecha UTC",
            "prov_label": "Fuente",
            "status_final": "final",
            "status_provisional": "provisional",
            "status_incomplete": "incompleto",
            "status_missing": "ausente",
        },
    },
}


def t(key: str, lang: str | None = None, **kwargs: object) -> str:
    """Resolve a dot-notated translation key (e.g. 'cli.config_title') in EN or ES."""
    active_lang = (lang or get_language()).lower()
    if active_lang not in STRUCTURED_TRANSLATIONS:
        active_lang = "en"
    if "." not in key:
        return key
    namespace, entry_key = key.split(".", 1)
    template = STRUCTURED_TRANSLATIONS[active_lang].get(namespace, {}).get(entry_key)
    if template is None:
        template = STRUCTURED_TRANSLATIONS["en"].get(namespace, {}).get(entry_key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def get_all_keys(lang: str) -> set[str]:
    """Return the complete set of dot-notated translation keys for a language."""
    registry = STRUCTURED_TRANSLATIONS.get(lang, {})
    keys: set[str] = set()
    for namespace, entries in registry.items():
        for entry_key in entries:
            keys.add(f"{namespace}.{entry_key}")
    return keys
