"""Tests verifying EN/ES localization symmetry and shared provenance formatters."""

from __future__ import annotations

import string
from datetime import UTC, datetime

from src.domain import DataSource, PeriodStatus, SourceMetadata, TaxonomyScope
from src.i18n import get_all_keys, t
from src.presentation.story.i18n import build_story_i18n
from src.presentation.views.common import (
    format_citation_text,
    format_official_link_html,
    format_period_status_marker,
    format_provenance_html,
    format_source_badge,
)


def _placeholders(template: str) -> set[str]:
    formatter = string.Formatter()
    return {name for _, name, _, _ in formatter.parse(template) if name is not None}


def test_cli_i18n_en_es_key_and_placeholder_parity() -> None:
    en_keys = get_all_keys("en")
    es_keys = get_all_keys("es")
    assert en_keys == es_keys
    assert len(en_keys) > 0
    for key in sorted(en_keys):
        en_val = t(key, lang="en")
        es_val = t(key, lang="es")
        assert en_val.strip(), f"Empty EN string for {key}"
        assert es_val.strip(), f"Empty ES string for {key}"
        assert _placeholders(en_val) == _placeholders(es_val), f"Placeholder mismatch in {key}"


def test_story_i18n_en_es_key_and_placeholder_parity() -> None:
    catalog = build_story_i18n("2026.12.009")
    assert set(catalog["en"]) == set(catalog["es"])
    for key in sorted(catalog["en"]):
        en_val = catalog["en"][key]
        es_val = catalog["es"][key]
        assert en_val.strip(), f"Empty EN story string for {key}"
        assert es_val.strip(), f"Empty ES story string for {key}"
        assert _placeholders(en_val) == _placeholders(es_val), f"Story placeholder mismatch: {key}"


def test_i18n_formatting_and_fallback() -> None:
    assert "sim 2026.12.001" in t("cli.version_label", lang="en", version="2026.12.001")
    assert "sim 2026.12.001" in t("cli.version_label", lang="es", version="2026.12.001")
    assert t("nonexistent.key", lang="en") == "nonexistent.key"


def test_shared_provenance_and_status_formatters() -> None:
    entry = SourceMetadata(
        source=DataSource.INE,
        dataset_id="79281",
        title="INE EPA 79281",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=79281",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281",
        retrieved_at=datetime(2026, 12, 23, 18, 0, tzinfo=UTC),
        sha256="a" * 64,
        local_path="ine/ine_table_79281.json",
        transport="ine-mcp",
    )
    assert format_source_badge(entry) == "INE:79281 (MCP)"
    assert "Fuente: INE:79281 (MCP)" in format_citation_text(entry, lang="es")
    assert "Source: INE:79281 (MCP)" in format_citation_text(entry, lang="en")

    html_en = format_provenance_html(entry, lang="en")
    html_es = format_provenance_html(entry, lang="es")
    assert "Source:" in html_en and "INE:79281 (MCP)" in html_en
    assert "Fuente:" in html_es and "https://www.ine.es/jaxiT3/Tabla.htm?t=79281" in html_es
    assert format_provenance_html(None) == ""
    link_html = format_official_link_html(entry, lang="en")
    assert 'href="https://www.ine.es/jaxiT3/Tabla.htm?t=79281"' in link_html
    assert 'title="https://www.ine.es/jaxiT3/Tabla.htm?t=79281"' in link_html
    assert ">www.ine.es <span" in link_html

    assert format_period_status_marker(PeriodStatus.FINAL, lang="en") == ("", "final")
    assert format_period_status_marker(PeriodStatus.PROVISIONAL, lang="en") == ("*", "provisional")
    assert format_period_status_marker(PeriodStatus.INCOMPLETE, lang="es") == ("*", "incompleto")
    assert format_period_status_marker(None, lang="es") == ("", "ausente")
