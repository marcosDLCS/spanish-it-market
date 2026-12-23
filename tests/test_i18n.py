"""Tests verifying EN/ES localization symmetry (src/i18n.py)."""

from __future__ import annotations

from src.i18n import get_all_keys, t


def test_i18n_en_es_key_parity() -> None:
    en_keys = get_all_keys("en")
    es_keys = get_all_keys("es")
    assert en_keys == es_keys
    assert len(en_keys) > 0


def test_i18n_formatting_and_fallback() -> None:
    assert "sim 2026.12.001" in t("cli.version_label", lang="en", version="2026.12.001")
    assert "sim 2026.12.001" in t("cli.version_label", lang="es", version="2026.12.001")
    assert t("nonexistent.key", lang="en") == "nonexistent.key"
