"""Offline tests for Eurostat JSON-stat 2.0 decoder and client."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from src.domain import PeriodStatus, TaxonomyScope
from src.ingestion.eurostat import EurostatClient, decode_jsonstat_cube
from src.ingestion.http import OfficialHttpClient


def _sample_jsonstat_sparse() -> dict[str, object]:
    return {
        "version": "2.0",
        "id": ["unit", "geo", "time"],
        "size": [2, 3, 2],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0, "THS": 1}}},
            "geo": {"category": {"index": {"ES": 0, "EL": 1, "EU27_2020": 2}}},
            "time": {"category": {"index": {"2024": 0, "2025": 1}}},
        },
        # Flat indices: (0,0,0)=0, (0,0,1)=1, (0,1,1)=3, (0,2,1)=5, (1,0,1)=7
        "value": {"0": 4.4, "1": 4.7, "3": 2.8, "5": 5.0, "7": 990.5},
        "status": {"1": "p", "5": "p"},
    }


def test_decode_jsonstat_sparse_and_dense() -> None:
    rows = decode_jsonstat_cube(_sample_jsonstat_sparse())
    assert len(rows) == 5
    es_2025 = next(
        r for r in rows if r["unit"] == "PC_EMP" and r["geo"] == "ES" and r["time"] == "2025"
    )
    assert es_2025["value"] == 4.7
    assert es_2025["status"] == "p"
    assert any(r["geo"] == "EL" for r in rows)

    dense_payload = {
        "id": ["unit", "geo", "time"],
        "size": [1, 1, 2],
        "dimension": {
            "unit": {"category": {"index": ["THS_PER"]}},
            "geo": {"category": {"index": ["ES"]}},
            "time": {"category": {"index": ["2024", "2025"]}},
        },
        "value": [700.0, None],
    }
    dense_rows = decode_jsonstat_cube(dense_payload)
    assert [r["value"] for r in dense_rows] == [700.0, None]


def test_eurostat_client_requests_all_eu27_and_separates_taxonomies(tmp_path: Path) -> None:
    captured_urls: list[httpx.URL] = []
    ict_bytes = json.dumps(_sample_jsonstat_sparse()).encode("utf-8")
    sector_bytes = json.dumps(
        {
            "id": ["unit", "geo", "time"],
            "size": [1, 2, 2],
            "dimension": {
                "unit": {"category": {"index": {"THS_PER": 0}}},
                "geo": {"category": {"index": {"ES": 0, "EU27_2020": 1}}},
                "time": {"category": {"index": {"2024": 0, "2025": 1}}},
            },
            "value": {"0": 720.0, "1": 750.0, "2": 6800.0, "3": 7000.0},
        }
    ).encode("utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(request.url)
        if "isoc_sks_itspt" in request.url.path:
            return httpx.Response(200, content=ict_bytes)
        return httpx.Response(200, content=sector_bytes)

    client = EurostatClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    ict_meta, ict_inds = client.fetch_ict_specialists(tmp_path, window_years=5)
    sec_meta, sec_inds = client.fetch_it_sector_employment(tmp_path, window_years=5)

    assert ict_meta.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
    assert sec_meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62
    geos = set(captured_urls[0].params.get_list("geo"))
    assert "EL" in geos and "EU27_2020" in geos and "ES" in geos
    assert len(geos) == 28  # 27 member states + EU27_2020

    pc_ind = next(i for i in ict_inds if i.unit == "PC_EMP")
    es_2025 = next(p for p in pc_ind.points if p.geo == "ES" and p.year == 2025)
    assert es_2025.status is PeriodStatus.PROVISIONAL
    assert len(sec_inds) == 1
    assert sec_inds[0].unit == "THS_PER"


def test_eurostat_client_fetches_ict_specialists_by_sex(tmp_path: Path) -> None:
    fixture = Path("tests/fixtures/eurostat_isoc_sks_itsps.json").read_bytes()
    captured: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.url)
        return httpx.Response(200, content=fixture)

    client = EurostatClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    meta, indicators = client.fetch_ict_specialists_by_sex(tmp_path, window_years=5)

    assert meta.dataset_id == "isoc_sks_itsps"
    assert meta.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
    assert set(captured[0].params.get_list("sex")) == {"F", "M"}
    ids = {i.indicator_id for i in indicators}
    assert "eurostat_isoc_sks_itsps_f_pc" in ids
    assert "eurostat_isoc_sks_itsps_m_pc" in ids
    fem = next(i for i in indicators if i.indicator_id == "eurostat_isoc_sks_itsps_f_pc")
    es_2025 = next(p for p in fem.points if p.geo == "ES" and p.year == 2025)
    assert es_2025.value == 19.8
    assert es_2025.status is PeriodStatus.PROVISIONAL


def test_eurostat_client_fetches_it_sector_labour_cost(tmp_path: Path) -> None:
    fixture = Path("tests/fixtures/eurostat_lc_lci_lev.json").read_bytes()
    captured: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.url)
        return httpx.Response(200, content=fixture)

    client = EurostatClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    meta, indicators = client.fetch_it_sector_labour_cost(tmp_path, window_years=5)

    assert meta.dataset_id == "lc_lci_lev"
    assert meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62
    assert captured[0].params.get("nace_r2") == "J"
    assert set(captured[0].params.get_list("lcstruct")) == {"D1_D4_MD5", "D11"}
    ids = {i.indicator_id for i in indicators}
    assert ids == {"eurostat_lc_lci_lev_d1_d4_md5_eur", "eurostat_lc_lci_lev_d11_eur"}
    total = next(i for i in indicators if i.indicator_id == "eurostat_lc_lci_lev_d1_d4_md5_eur")
    es_2025 = next(p for p in total.points if p.geo == "ES" and p.year == 2025)
    assert es_2025.value == 37.5
    assert es_2025.status is PeriodStatus.PROVISIONAL
