"""Offline tests for DataDoctor integrity audits and `sim doctor` CLI."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from src.cli import app
from src.domain import DataSource, TaxonomyScope
from src.ingestion.doctor import AuditSeverity, DataDoctor
from src.ingestion.manifest import ManifestManager

runner = CliRunner()


def _seed_eurostat_snapshot(input_dir: Path, retrieved_at: datetime) -> None:
    payload = {
        "id": ["unit", "geo", "time"],
        "size": [1, 2, 2],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0}}},
            "geo": {"category": {"index": {"ES": 0, "EU27_2020": 1}}},
            "time": {"category": {"index": {"2024": 0, "2025": 1}}},
        },
        "value": {"0": 4.4, "1": 4.7, "2": 4.8, "3": 5.0},
        "status": {"1": "p", "3": "p"},
    }
    manager = ManifestManager(input_dir)
    meta = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="eurostat_isoc_sks_itspt.json",
        raw_bytes=json.dumps(payload).encode("utf-8"),
        dataset_id="isoc_sks_itspt",
        title="Eurostat ICT specialists",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        retrieved_at=retrieved_at,
        http_status=200,
    )
    manager.save_entries([meta])


def test_doctor_reports_missing_manifest(tmp_path: Path) -> None:
    report = DataDoctor().audit(tmp_path)
    assert report.manifest_valid is False
    assert report.has_errors is True


def test_doctor_detects_provisional_and_staleness(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    _seed_eurostat_snapshot(tmp_path, retrieved_at=now - timedelta(days=40))

    report = DataDoctor(stale_after_days=35).audit(tmp_path, now=now)
    assert report.manifest_valid is True
    assert report.has_errors is False
    assert report.has_warnings is True
    assert DataSource.INE in report.missing_sources
    assert DataSource.SEPE in report.missing_sources
    res = report.results[0]
    assert res.sha_ok is True
    assert res.schema_ok is True
    assert res.is_stale is True
    assert res.provisional_points == 2
    assert res.severity is AuditSeverity.WARNING


def test_doctor_detects_sha_tampering(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    _seed_eurostat_snapshot(tmp_path, retrieved_at=now)
    (tmp_path / "eurostat" / "eurostat_isoc_sks_itspt.json").write_bytes(b"{}")

    report = DataDoctor().audit(tmp_path, now=now)
    assert report.has_errors is True
    assert report.results[0].sha_ok is False
    assert report.results[0].severity is AuditSeverity.ERROR


def test_cli_doctor_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    res_fail = runner.invoke(app, ["doctor"])
    assert res_fail.exit_code == 1

    _seed_eurostat_snapshot(tmp_path / ".input", retrieved_at=datetime.now(UTC))
    res_ok = runner.invoke(app, ["doctor", "--lang", "es"])
    assert res_ok.exit_code == 0
    assert "isoc_sks_itspt" in res_ok.output
