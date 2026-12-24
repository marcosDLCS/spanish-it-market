"""Tests for repository hygiene scanner, secret masking, and HTTPS allowlist guards."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from src.domain import OFFICIAL_ALLOWED_HOSTS, ValidationError, validate_official_https_url
from src.ingestion.http import OfficialHttpClient
from src.ingestion.ine_mcp import IneMcpClient
from src.security import (
    audit_pyproject_dependencies,
    check_forbidden_tracked_path,
    main,
    mask_sensitive,
    parse_unified_diff_additions,
    scan_text,
)


def test_mask_sensitive_redacts_middle() -> None:
    sample = "gh" + "p_" + "A" * 36
    masked = mask_sensitive(sample)
    assert masked.startswith("ghp_")
    assert "***" in masked
    assert sample not in masked
    assert mask_sensitive("short") == "***"


def test_scan_text_detects_secrets_and_local_paths() -> None:
    gh_tok = "gh" + "p_" + "1234567890" * 4
    aws_tok = "AK" + "IA" + "IOSFODNN7EXAMPLE"
    local_p = "/" + "Us" + "ers/alice/secret.csv"
    file_u = "fi" + "le:///etc/passwd"

    sample = f"token = '{gh_tok}'\naws = {aws_tok}\npath = {local_p}\nuri = {file_u}\n"
    findings = scan_text(sample, "sample.py")
    rules = {f.rule for f in findings}
    assert "GitHub token" in rules
    assert "AWS access key" in rules
    assert "POSIX home path" in rules
    assert "file URI" in rules
    for item in findings:
        assert gh_tok not in item.excerpt
        assert aws_tok not in item.excerpt


def test_check_forbidden_tracked_path() -> None:
    assert check_forbidden_tracked_path(".input/manifest.json") is not None
    assert check_forbidden_tracked_path(".curated/curated_dataset.json") is not None
    assert check_forbidden_tracked_path(".output/report.html") is not None
    assert check_forbidden_tracked_path(".venv/bin/python") is not None
    assert check_forbidden_tracked_path("src/security.py") is None


def test_parse_unified_diff_ignores_deletions() -> None:
    tok = "gh" + "p_" + "Z" * 36
    diff = f"diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n-old = '{tok}'\n+new = 'clean'\n"
    additions = parse_unified_diff_additions(diff)
    assert additions == [("a.py", "new = 'clean'")]


def test_workspace_security_scan_clean() -> None:
    assert main(["--files-only"]) == 0


def test_scan_path_flags_violation(tmp_path: Path) -> None:
    bad = tmp_path / "leak.txt"
    bad.write_text("Bearer " + "x" * 28 + "\n", encoding="utf-8")
    assert main(["--scan", str(bad)]) == 1


@pytest.mark.parametrize(
    "host",
    sorted(OFFICIAL_ALLOWED_HOSTS),
)
def test_official_https_allowlist_accepts_expected_hosts(host: str) -> None:
    url = f"https://{host}/dataset"
    assert validate_official_https_url(url) == url


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281",
        "https://untrusted.example.org/data.json",
        "https://ec.europa.eu.evil.example/data",
    ],
)
def test_http_client_enforces_allowlist(bad_url: str) -> None:
    client = OfficialHttpClient(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, content=b"{}"))
    )
    with pytest.raises(ValidationError):
        client.get(bad_url)


def test_ine_mcp_rejects_non_loopback_http() -> None:
    with pytest.raises(ValidationError):
        IneMcpClient(mcp_url="http://ine-mcp.example.com/mcp")


def test_audit_pyproject_dependencies_passes_repo_and_flags_issues(tmp_path: Path) -> None:
    assert audit_pyproject_dependencies(Path("pyproject.toml")) == []

    bad = tmp_path / "pyproject.toml"
    bad.write_text(
        '[project]\ndependencies = ["httpx", "pandas>=2.0", "rich>=13.9.0"]\n',
        encoding="utf-8",
    )
    findings = audit_pyproject_dependencies(bad)
    rules = {(f.rule, f.excerpt) for f in findings}
    assert ("unpinned dependency", "httpx") in rules
    assert ("disallowed runtime dependency", "pandas") in rules
