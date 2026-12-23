"""Offline tests for FetchService orchestration and `sim fetch` CLI wiring."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from src.cli import app
from src.domain import DataSource
from src.ingestion.eurostat import EurostatClient
from src.ingestion.http import OfficialHttpClient
from src.ingestion.ine_api import IneApiClient
from src.ingestion.ine_mcp import IneMcpClient
from src.ingestion.manifest import ManifestManager
from src.ingestion.sepe import SepeClient
from src.services.fetch_service import FetchService

runner = CliRunner()


def _make_service(tmp_http: OfficialHttpClient) -> FetchService:
    return FetchService(
        ine_api_client=IneApiClient(http_client=tmp_http),
        eurostat_client=EurostatClient(http_client=tmp_http),
        sepe_client=SepeClient(http_client=tmp_http),
    )


def test_fetch_service_runs_all_sources_and_writes_manifest(tmp_path: Path) -> None:
    ine_payload = [
        {
            "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J).",
            "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 780.0}],
        }
    ]
    eurostat_payload = {
        "id": ["unit", "geo", "time"],
        "size": [1, 1, 1],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0}}},
            "geo": {"category": {"index": {"ES": 0}}},
            "time": {"category": {"index": {"2025": 0}}},
        },
        "value": {"0": 4.7},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "servicios.ine.es":
            return httpx.Response(200, json=ine_payload)
        if request.url.host == "datos.gob.es":
            return httpx.Response(200, json={"result": {"items": []}})
        return httpx.Response(200, json=eurostat_payload)

    service = _make_service(OfficialHttpClient(transport=httpx.MockTransport(handler)))
    summary = service.fetch(tmp_path, window_years=5)

    assert summary.manifest_path == tmp_path / "manifest.json"
    assert summary.manifest is not None
    # INE + 2 Eurostat datasets persisted; SEPE skipped (no URL/local file).
    assert len(summary.manifest.entries) == 3
    statuses = {item.source: item.status for item in summary.items}
    assert statuses[DataSource.INE] == "OK"
    assert statuses[DataSource.EUROSTAT] == "OK"
    assert statuses[DataSource.SEPE] == "SKIP"
    assert ManifestManager(tmp_path).verify() == []


def test_fetch_service_supports_ine_mcp_flag(tmp_path: Path) -> None:
    mcp_payload = {
        "data": [
            {
                "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J).",
                "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 785.0}],
            }
        ]
    }
    mcp_client = IneMcpClient(
        rpc_caller=lambda method, params: {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"content": [{"type": "text", "text": json.dumps(mcp_payload)}]},
        }
    )
    service = FetchService(ine_mcp_client=mcp_client)
    summary = service.fetch(
        tmp_path,
        sources=[DataSource.INE],
        use_ine_mcp=True,
    )
    assert len(summary.items) == 1
    assert summary.items[0].metadata is not None
    assert summary.items[0].metadata.transport == "ine-mcp"
    assert ManifestManager(tmp_path).verify() == []


def test_fetch_service_cleans_stale_input_before_fetching(tmp_path: Path) -> None:
    stale_dir = tmp_path / "ine"
    stale_dir.mkdir(parents=True)
    stale_file = stale_dir / "ine_table_79281.json"
    stale_file.write_text("[]", encoding="utf-8")
    stale_manifest = tmp_path / "manifest.json"
    stale_manifest.write_text("{}", encoding="utf-8")

    mcp_payload = {
        "data": [
            {
                "Nombre": "Ocupados. Total Nacional. Ambos sexos. Información y comunicaciones. Valor absoluto.",
                "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 822.2}],
            }
        ]
    }
    mcp_client = IneMcpClient(
        rpc_caller=lambda method, params: {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"content": [{"type": "text", "text": json.dumps(mcp_payload)}]},
        }
    )
    service = FetchService(ine_mcp_client=mcp_client)
    summary = service.fetch(tmp_path, sources=[DataSource.INE], use_ine_mcp=True)

    assert not stale_file.exists()
    assert summary.manifest is not None
    assert len(summary.manifest.entries) == 1
    assert summary.manifest.entries[0].dataset_id == "65123"
    assert ManifestManager(tmp_path).verify() == []


def test_cli_fetch_invokes_service_and_renders_80_col_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    def fake_fetch(self: FetchService, input_dir: Path, **kwargs: object) -> object:
        from src.services.fetch_service import FetchItemResult, FetchSummary

        return FetchSummary(
            manifest_path=None,
            manifest=None,
            items=(
                FetchItemResult(
                    source=DataSource.SEPE,
                    dataset_id="paro_datos",
                    taxonomy="-",
                    point_count=0,
                    sha256_short="-",
                    status="SKIP",
                ),
            ),
        )

    monkeypatch.setattr(FetchService, "fetch", fake_fetch)
    res = runner.invoke(app, ["fetch", "--source", "sepe"])
    assert res.exit_code == 0
    assert "sepe" in res.output
    assert "SKIP" in res.output
