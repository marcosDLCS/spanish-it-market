"""Tests for persistent configuration and directory helpers (src/config.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.config import (
    AppConfig,
    clear_directory,
    ensure_directories,
    load_config,
    normalize_language_code,
    save_config,
    validate_window_years,
)
from src.domain.exceptions import ConfigError


def test_normalize_language_code() -> None:
    assert normalize_language_code("en") == "en"
    assert normalize_language_code("English") == "en"
    assert normalize_language_code("ES") == "es"
    assert normalize_language_code("español") == "es"
    with pytest.raises(ConfigError):
        normalize_language_code("fr")


def test_validate_window_years() -> None:
    assert validate_window_years(5) == 5
    for bad in (0, -2, 16, True):
        with pytest.raises(ConfigError):
            validate_window_years(bad)


def test_config_roundtrip(tmp_path: Path) -> None:
    cfg_path = tmp_path / ".sim_config.json"
    cfg = AppConfig(
        language="es",
        window_years=7,
        ine_mcp_enabled=True,
        ine_mcp_url="http://127.0.0.1:8000/mcp",
        version="2026.12.001",
    )
    save_config(cfg, cfg_path)
    loaded = load_config(cfg_path)
    assert loaded == cfg


def test_load_missing_returns_defaults(tmp_path: Path) -> None:
    loaded = load_config(tmp_path / "missing.json")
    assert loaded == AppConfig()


def test_ensure_and_clear_directories(tmp_path: Path) -> None:
    cfg = AppConfig(
        input_dir=str(tmp_path / ".input"),
        curated_dir=str(tmp_path / ".curated"),
        output_dir=str(tmp_path / ".output"),
    )
    ensure_directories(cfg)
    assert (tmp_path / ".input" / "ine").is_dir()
    assert (tmp_path / ".input" / "sepe").is_dir()
    assert (tmp_path / ".input" / "eurostat").is_dir()

    sample = tmp_path / ".output" / "report.html"
    sample.write_text("<html/>", "utf-8")
    removed = clear_directory(tmp_path / ".output")
    assert removed == 1
    assert not sample.exists()
    assert (tmp_path / ".output").is_dir()
