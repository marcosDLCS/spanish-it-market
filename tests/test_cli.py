"""Tests for the lazy Typer CLI (src/cli.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from src.cli import app
from src.version import get_version

runner = CliRunner()


def test_cli_version_flag() -> None:
    res = runner.invoke(app, ["-V"])
    assert res.exit_code == 0
    assert get_version() in res.output


def test_cli_bare_overview_plain() -> None:
    res = runner.invoke(app, ["--plain"])
    assert res.exit_code == 0
    assert "SPANISH IT MARKET" in res.output
    for cmd in ("fetch", "doctor", "report", "config", "clean"):
        assert cmd in res.output


def test_cli_config_and_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    res_set = runner.invoke(app, ["config", "--lang", "es", "--years", "6"])
    assert res_set.exit_code == 0
    assert (tmp_path / ".sim_config.json").is_file()

    (tmp_path / ".output").mkdir()
    (tmp_path / ".output" / "report.html").write_text("<html/>", "utf-8")
    res_clean = runner.invoke(app, ["clean", "--yes"])
    assert res_clean.exit_code == 0
    assert not (tmp_path / ".output" / "report.html").exists()


def test_cli_config_invalid_lang_exits_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(app, ["config", "--lang", "de"])
    assert res.exit_code == 1
    assert "Unsupported language" in res.output
    assert "Traceback" not in res.output


def test_cli_pending_commands_exit_zero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    for cmd in ("fetch", "doctor", "report"):
        res = runner.invoke(app, [cmd])
        assert res.exit_code == 0
