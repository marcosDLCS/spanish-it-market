"""Tests for ManifestManager and OfficialHttpClient."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from src.domain import DataSource, IngestionError, TaxonomyScope, ValidationError
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager, compute_sha256


def test_manifest_write_merge_and_verify(tmp_path: Path) -> None:
    manager = ManifestManager(tmp_path)
    raw = b'{"ok": true}'
    meta = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="sample.json",
        raw_bytes=raw,
        dataset_id="isoc_sks_itspt",
        title="Sample",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        retrieved_at=datetime(2026, 12, 23, 18, 0, tzinfo=UTC),
        http_status=200,
    )
    assert meta.sha256 == compute_sha256(raw)
    manager.save_entries([meta])
    assert manager.verify() == []

    # Tampering breaks SHA-256 verification.
    (tmp_path / "eurostat" / "sample.json").write_bytes(b'{"tampered": true}')
    errors = manager.verify()
    assert len(errors) == 1
    assert "mismatch" in errors[0].lower()


def test_manifest_rejects_bad_filename(tmp_path: Path) -> None:
    manager = ManifestManager(tmp_path)
    with pytest.raises(ValidationError):
        manager.write_snapshot(
            source=DataSource.INE,
            filename="../bad.json",
            raw_bytes=b"{}",
            dataset_id="79281",
            title="Bad",
            taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
            official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=79281",
            api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281",
            retrieved_at=datetime(2026, 12, 23, 18, 0, tzinfo=UTC),
        )


def test_http_client_retries_and_blocks_cross_host_redirect() -> None:
    attempts = 0

    def retry_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, headers={"Retry-After": "0"})
        return httpx.Response(200, content=b'[{"ok": 1}]')

    client = OfficialHttpClient(
        transport=httpx.MockTransport(retry_handler),
        max_retries=2,
        backoff_base=0.0,
        sleep_fn=lambda _: None,
    )
    payload = client.get("https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281")
    assert attempts == 2
    assert payload.status_code == 200

    def redirect_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://evil.example.com/steal"})

    bad_client = OfficialHttpClient(transport=httpx.MockTransport(redirect_handler))
    with pytest.raises(ValidationError, match="not in the official allowlist"):
        bad_client.get("https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281")

    def error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    err_client = OfficialHttpClient(transport=httpx.MockTransport(error_handler), max_retries=0)
    with pytest.raises(IngestionError, match="HTTP 404"):
        err_client.get("https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281")
