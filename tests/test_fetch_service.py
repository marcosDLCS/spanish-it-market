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
        if request.url.host == "www.sepe.es":
            return httpx.Response(200, text="<html></html>")
        return httpx.Response(200, json=eurostat_payload)

    service = _make_service(OfficialHttpClient(transport=httpx.MockTransport(handler)))
    summary = service.fetch(tmp_path, window_years=5)

    assert summary.manifest_path == tmp_path / "manifest.json"
    assert summary.manifest is not None
    # 2 INE (EPA + ETCL 6036) + 4 Eurostat datasets persisted; SEPE skipped.
    assert len(summary.manifest.entries) == 6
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
    assert summary.manifest.entries[0].dataset_id == "65134"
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


def test_selective_fetch_preserves_unaffected_sources_and_manifest(tmp_path: Path) -> None:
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
    ine_payload = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 400.0}],
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "servicios.ine.es":
            return httpx.Response(200, json=ine_payload)
        return httpx.Response(200, json=eurostat_payload)

    service = _make_service(OfficialHttpClient(transport=httpx.MockTransport(handler)))
    initial = service.fetch(tmp_path, sources=[DataSource.EUROSTAT])
    assert initial.manifest is not None
    assert len(initial.manifest.entries) == 4
    eurostat_file = tmp_path / "eurostat" / "eurostat_isoc_sks_itspt.json"
    assert eurostat_file.is_file()

    # Selective fetch of INE must keep Eurostat snapshot files and manifest entries intact.
    updated = service.fetch(tmp_path, sources=[DataSource.INE])
    assert eurostat_file.is_file()
    assert updated.manifest is not None
    sources = {e.source for e in updated.manifest.entries}
    assert sources == {DataSource.EUROSTAT, DataSource.INE}
    assert ManifestManager(tmp_path).verify() == []


def test_selective_sepe_fetch_preserves_and_ingests_local_files(tmp_path: Path) -> None:
    sepe_dir = tmp_path / "sepe"
    sepe_dir.mkdir(parents=True)
    local_csv = sepe_dir / "sepe_paro_cno11_2025_12.csv"
    local_csv.write_text(
        "periodo;cno;parados\n2025-12;271;1200\n2025-12;381;800\n",
        encoding="utf-8",
    )

    service = _make_service(
        OfficialHttpClient(transport=httpx.MockTransport(lambda req: httpx.Response(404)))
    )
    summary = service.fetch(tmp_path, sources=[DataSource.SEPE])

    assert local_csv.is_file()
    assert summary.manifest is not None
    assert len(summary.manifest.entries) == 1
    assert summary.manifest.entries[0].source is DataSource.SEPE
    assert summary.items[0].status == "OK"
    assert ManifestManager(tmp_path).verify() == []


def test_fresh_fetch_wipes_unaffected_sources(tmp_path: Path) -> None:
    other_file = tmp_path / "eurostat" / "stale.json"
    other_file.parent.mkdir(parents=True)
    other_file.write_text("{}", encoding="utf-8")

    ine_payload = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 400.0}],
        }
    ]
    service = _make_service(
        OfficialHttpClient(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, json=ine_payload))
        )
    )
    summary = service.fetch(tmp_path, sources=[DataSource.INE], fresh=True)
    assert not other_file.exists()
    assert summary.manifest is not None
    assert len(summary.manifest.entries) == 2


def test_cli_fetch_validates_ine_table_option(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    bad = runner.invoke(app, ["fetch", "--source", "ine", "--ine-table", "99999"])
    assert bad.exit_code == 1
    assert "99999" in bad.output

    captured: dict[str, object] = {}

    def fake_fetch(self: FetchService, input_dir: Path, **kwargs: object) -> object:
        from src.services.fetch_service import FetchSummary

        captured.update(kwargs)
        return FetchSummary(manifest_path=None, manifest=None, items=())

    monkeypatch.setattr(FetchService, "fetch", fake_fetch)
    good = runner.invoke(app, ["fetch", "--source", "ine", "--ine-table", "65123", "--fresh"])
    assert good.exit_code == 0
    assert captured["ine_table_id"] == "65123"
    assert captured["fresh"] is True
