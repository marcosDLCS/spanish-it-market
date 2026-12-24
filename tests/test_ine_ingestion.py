"""Offline tests for direct INE Tempus3 API and optional --ine-mcp adapter."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import httpx
import pytest

from src.domain import IngestionError, PeriodStatus, TaxonomyScope, ValidationError
from src.ingestion.http import OfficialHttpClient
from src.ingestion.ine_api import IneApiClient
from src.ingestion.ine_mcp import IneMcpClient

SAMPLE_INE_SERIES = [
    {
        "COD": "EPA1",
        "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J). Valores absolutos.",
        "Data": [
            {"Anyo": 2020, "FK_Periodo": 22, "Valor": 610.5, "FK_TipoDato": 1},
            {"Anyo": 2021, "FK_Periodo": 22, "Valor": 640.0, "FK_TipoDato": 1},
            {"Anyo": 2025, "FK_Periodo": 19, "Valor": 780.2, "FK_TipoDato": 2},
            {"Anyo": 2025, "FK_Periodo": 20, "Valor": None, "Secreto": True},
        ],
    },
    {
        "COD": "EPA2",
        "Nombre": "Total Nacional. Hombres. Información y comunicaciones (Sección J). Valores absolutos.",
        "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 500.0}],
    },
    {
        "COD": "EPA3",
        "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J). Porcentaje.",
        "Data": [{"Anyo": 2025, "FK_Periodo": 19, "Valor": 3.7, "T3_TipoDato": "Provisional"}],
    },
]


def test_ine_api_client_parses_and_persists_raw_snapshot(tmp_path: Path) -> None:
    raw_bytes = json.dumps(SAMPLE_INE_SERIES).encode("utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "servicios.ine.es"
        return httpx.Response(200, content=raw_bytes)

    client = IneApiClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    meta, indicators = client.fetch_table(tmp_path, table_id="79281", window_years=5)

    assert meta.transport == "http"
    assert meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62
    assert (tmp_path / meta.local_path).read_bytes() == raw_bytes
    # Hombres series filtered out; absolute + percentage remain.
    assert len(indicators) == 2

    abs_ind = next(i for i in indicators if i.unit == "THS_PER")
    # Window anchored to 2025 -> 2021..2025 excludes 2020.
    periods = [p.period for p in abs_ind.points]
    assert periods == ["2021Q4", "2025Q1", "2025Q2"]
    assert abs_ind.points[1].status is PeriodStatus.PROVISIONAL
    assert abs_ind.points[2].value is None  # Secreto preserved as None

    pct_ind = next(i for i in indicators if i.unit == "PC_EMP")
    assert pct_ind.points[0].status is PeriodStatus.PROVISIONAL


def test_ine_api_client_rejects_ine_error_object(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "Tabla no encontrada"})

    client = IneApiClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    with pytest.raises(IngestionError, match="Tabla no encontrada"):
        client.fetch_table(tmp_path, table_id="99999")


def test_ine_mcp_client_http_transport(tmp_path: Path) -> None:
    tool_result = {
        "results": [
            {
                "table_id": "79281",
                "source": {"url": "https://www.ine.es/jaxiT3/Tabla.htm?t=79281"},
                "data": SAMPLE_INE_SERIES,
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        assert body["params"]["name"] == "ine_select_multiple_table_data"
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"content": [{"type": "text", "text": json.dumps(tool_result)}]},
            },
        )

    client = IneMcpClient(
        mcp_url="http://127.0.0.1:8000/mcp",
        transport=httpx.MockTransport(handler),
    )
    meta, indicators = client.fetch_table(tmp_path, table_id="79281", window_years=5)
    assert meta.transport == "ine-mcp"
    assert meta.official_url == "https://www.ine.es/jaxiT3/Tabla.htm?t=79281"
    assert len(indicators) == 2


def test_ine_mcp_client_stdio_callable_and_url_guard(tmp_path: Path) -> None:
    def fake_rpc(method: str, params: Mapping[str, object]) -> Mapping[str, object]:
        assert method == "tools/call"
        assert params["name"] == "ine_select_multiple_table_data"
        payload = {"data": SAMPLE_INE_SERIES}
        return {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"content": [{"type": "text", "text": json.dumps(payload)}]},
        }

    client = IneMcpClient(rpc_caller=fake_rpc, mcp_command="uvx ine-mcp")
    meta, indicators = client.fetch_table(tmp_path, table_id="79281")
    assert meta.transport == "ine-mcp"
    assert meta.api_url == "stdio://uvx ine-mcp"
    assert len(indicators) == 2

    with pytest.raises(ValidationError, match="HTTPS or loopback"):
        IneMcpClient(mcp_url="http://remote.example.com/mcp")


def test_ine_real_65123_and_79281_series_filtering(tmp_path: Path) -> None:
    # Mirrors exact INE 65123 (CNAE-2009) & 79281 (CNAE-2025) series labels.
    real_series = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Fabricación de productos informáticos, electrónicos y ópticos. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 43.1}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Actividades de programación y emisión de radio y televisión. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 33.9}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Información y comunicaciones. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 822.2}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Programación, consultoría y otras actividades relacionadas con la informática. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 563.4}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Telecomunicaciones, programación informática, consultoría, infraestructura informática y otros servicios de información. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 678.0}],
        },
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=real_series)

    client = IneApiClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    meta, indicators = client.fetch_table(tmp_path, table_id="65123")
    assert meta.dataset_id == "65123"
    assert meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62
    # Manufacturing and radio/TV excluded; Section J, Division 62, and CNAE-2025 aggregate kept.
    assert len(indicators) == 3
    ids = [i.indicator_id for i in indicators]
    assert any("_secj_" in i for i in ids)
    assert any("_div62_" in i for i in ids)


def test_ine_65134_default_cno_occupations_and_combined_total(tmp_path: Path) -> None:
    occ_series = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [
                {"Anyo": 2025, "FK_Periodo": 21, "Valor": 300.5, "FK_TipoDato": 1},
                {"Anyo": 2026, "FK_Periodo": 21, "Valor": 321.2, "FK_TipoDato": 2},
            ],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Hombres. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 240.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Técnicos de las tecnologías de la información y las comunicaciones (TIC). Valor absoluto.",
            "Data": [
                {"Anyo": 2025, "FK_Periodo": 21, "Valor": 438.4, "FK_TipoDato": 1},
                {"Anyo": 2026, "FK_Periodo": 21, "Valor": 459.2, "FK_TipoDato": 1},
            ],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Directores de producción. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 120.0}],
        },
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/65134")
        return httpx.Response(200, json=occ_series)

    client = IneApiClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    meta, indicators = client.fetch_table(tmp_path)  # default table = 65134
    assert meta.dataset_id == "65134"
    assert meta.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO

    ids = {i.indicator_id for i in indicators}
    assert any("_cno27_ths_" in i for i in ids)
    assert any("_cno38_ths_" in i for i in ids)
    total_ind = next(i for i in indicators if i.indicator_id == "ine_65134_ict_total_ths")
    assert [(p.period, p.value, p.status) for p in total_ind.points] == [
        ("2025Q3", 738.9, PeriodStatus.FINAL),
        ("2026Q3", 780.4, PeriodStatus.PROVISIONAL),
    ]


def test_ine_65134_synthesizes_gender_share_strictly_on_shared_quarters(tmp_path: Path) -> None:
    gender_series = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 320.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Técnicos de las tecnologías de la información y las comunicaciones (TIC). Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 460.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Hombres. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 240.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Mujeres. Profesionales de las tecnologías de la información. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 80.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Hombres. Técnicos de las tecnologías de la información y las comunicaciones (TIC). Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 360.0}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Mujeres. Técnicos de las tecnologías de la información y las comunicaciones (TIC). Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 100.0, "FK_TipoDato": 2}],
        },
    ]
    client = IneApiClient(
        http_client=OfficialHttpClient(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, json=gender_series))
        )
    )
    _, indicators = client.fetch_table(tmp_path, table_id="65134")
    total_ind = next(i for i in indicators if i.indicator_id == "ine_65134_ict_total_ths")
    assert total_ind.points[0].value == 780.0
    assert total_ind.points[0].status is PeriodStatus.FINAL

    share_ind = next(i for i in indicators if i.indicator_id == "ine_65134_ict_female_share_pct")
    # (80 + 100) / (240 + 360 + 80 + 100) = 180 / 780 = 23.08%
    assert share_ind.points[0].value == 23.08
    assert share_ind.points[0].status is PeriodStatus.PROVISIONAL


def test_ine_etcl_6036_parses_section_j_hourly_costs(tmp_path: Path) -> None:
    fixture = Path("tests/fixtures/ine_etcl_6036.json").read_bytes()
    client = IneApiClient(
        http_client=OfficialHttpClient(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, content=fixture))
        )
    )
    meta, indicators = client.fetch_labour_cost_table(tmp_path, window_years=5)
    assert meta.dataset_id == "6036"
    assert meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62

    by_id = {i.indicator_id: i for i in indicators}
    assert set(by_id) == {"ine_6036_secj_total_eur_hr", "ine_6036_secj_wage_eur_hr"}
    total = by_id["ine_6036_secj_total_eur_hr"]
    assert [(p.period, p.value, p.status) for p in total.points] == [
        ("2024Q1", 34.1, PeriodStatus.FINAL),
        ("2024Q2", 35.4, PeriodStatus.FINAL),
        ("2025Q1", 36.2, PeriodStatus.PROVISIONAL),
        ("2025Q2", None, PeriodStatus.FINAL),  # Secreto preserved as None
    ]
    wage = by_id["ine_6036_secj_wage_eur_hr"]
    assert wage.points[-1].value == 27.4


@pytest.mark.parametrize(
    "bad_cmd",
    [
        "",
        "   ",
        "uvx ine-mcp; rm -rf /",
        "uvx ine-mcp | cat",
        "uvx ine-mcp && echo pwn",
        "uvx `whoami`",
        "$(evil) ine-mcp",
        "../bin/ine-mcp",
    ],
)
def test_ine_mcp_rejects_unsafe_stdio_commands(bad_cmd: str) -> None:
    with pytest.raises(ValidationError):
        IneMcpClient(mcp_command=bad_cmd)


@pytest.mark.parametrize(
    "bad_url",
    [
        "https://user:pass@example.com/mcp",
        "https://example.com:99999/mcp",
        "ftp://example.com/mcp",
    ],
)
def test_ine_mcp_rejects_credentials_and_bad_ports(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        IneMcpClient(mcp_url=bad_url)
