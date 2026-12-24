"""End-to-end offline workflow test (`fetch -> doctor -> report`) and dependency audit."""

from __future__ import annotations

import time
import tomllib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from src.cli import app
from src.ingestion.manifest import ManifestManager

runner = CliRunner()
REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_BLOAT_DEPS = (
    "chartjs",
    "plotly",
    "bokeh",
    "matplotlib",
    "seaborn",
    "dash",
    "streamlit",
    "pandas",
    "numpy",
)


def test_offline_end_to_end_pipeline_under_three_seconds(
    seeded_workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(seeded_workspace)
    start = time.perf_counter()

    input_dir = seeded_workspace / ".input"
    assert ManifestManager(input_dir).verify() == []

    res_doctor = runner.invoke(app, ["--plain", "doctor"])
    assert res_doctor.exit_code == 0, res_doctor.output
    assert "isoc_sks_itspt" in res_doctor.output
    assert "isoc_sks_itsps" in res_doctor.output
    assert "lfsa_egan2" in res_doctor.output
    assert "lc_lci_lev" in res_doctor.output
    assert "65134" in res_doctor.output
    assert "6036" in res_doctor.output

    res_report = runner.invoke(app, ["--plain", "report", "--lang", "en"])
    assert res_report.exit_code == 0, res_report.output

    curated_dir = seeded_workspace / ".curated"
    assert (curated_dir / "curated_dataset.json").is_file()
    assert (curated_dir / "ict_specialists_isco.csv").is_file()
    assert (curated_dir / "it_sector_nace_j62.csv").is_file()

    report_html = seeded_workspace / ".output" / "sim_it_market_report.html"
    assert report_html.is_file()
    html_text = report_html.read_text(encoding="utf-8")
    assert "isoc_sks_itspt" in html_text
    assert "isoc_sks_itsps" in html_text
    assert "lc_lci_lev" in html_text
    assert "65134" in html_text
    assert "6036" in html_text
    # Strict taxonomy separation: NACE labour-cost datasets must never leak into ISCO CSV.
    isco_csv = (curated_dir / "ict_specialists_isco.csv").read_text(encoding="utf-8")
    nace_csv = (curated_dir / "it_sector_nace_j62.csv").read_text(encoding="utf-8")
    assert "lc_lci_lev" not in isco_csv and ",6036," not in isco_csv
    assert "lc_lci_lev" in nace_csv and ",6036," in nace_csv
    assert "sepe_paro_cno11_it" in html_text
    assert "sepe_paro_cnae09_it" in html_text

    elapsed = time.perf_counter() - start
    assert elapsed < 3.0, f"Offline end-to-end workflow exceeded 3.0s budget: {elapsed:.2f}s"


def test_pyproject_is_single_lean_dependency_source() -> None:
    assert not (REPO_ROOT / "requirements.txt").exists()
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    deps: list[str] = list(data["project"]["dependencies"])
    assert len(deps) <= 6, f"Runtime dependencies should stay lean (got {len(deps)}): {deps}"
    joined = " ".join(deps).lower()
    for banned in FORBIDDEN_BLOAT_DEPS:
        assert banned not in joined, f"Unexpected heavy dependency '{banned}' in pyproject.toml"
