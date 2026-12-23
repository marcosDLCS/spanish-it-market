"""Tests for CalVer version management (src/version.py)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from src.version import (
    bump_version_files,
    check_version_consistency,
    generate_next_version,
    parse_version,
)


def test_parse_version_valid() -> None:
    assert parse_version("2026.12.001") == (2026, 12, 1)
    assert parse_version(" 2027.01.042 ") == (2027, 1, 42)


@pytest.mark.parametrize("bad", ["1.0.0", "2026.1.001", "2026.12.1", "invalid"])
def test_parse_version_invalid(bad: str) -> None:
    with pytest.raises(ValueError, match="Invalid version format"):
        parse_version(bad)


def test_generate_next_version_same_and_new_month() -> None:
    dec = datetime(2026, 12, 23)
    jan = datetime(2027, 1, 5)
    assert generate_next_version("2026.12.003", target_date=dec) == "2026.12.004"
    assert generate_next_version("2026.12.003", target_date=jan) == "2027.01.001"
    assert generate_next_version(None, target_date=dec) == "2026.12.001"


def test_bump_and_check_version_consistency(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "2026.12.001"\n', "utf-8")
    (tmp_path / "src" / "version.py").write_text('__version__ = "2026.12.001"\n', "utf-8")

    valid, msg = check_version_consistency(tmp_path)
    assert valid is True
    assert "2026.12.001" in msg

    bumped = bump_version_files(tmp_path, target_date=datetime(2026, 12, 23))
    assert bumped == "2026.12.002"
    valid_after, _ = check_version_consistency(tmp_path)
    assert valid_after is True


def test_check_version_mismatch_detected(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "2026.12.002"\n', "utf-8")
    (tmp_path / "src" / "version.py").write_text('__version__ = "2026.12.001"\n', "utf-8")

    valid, msg = check_version_consistency(tmp_path)
    assert valid is False
    assert "mismatch" in msg.lower()
