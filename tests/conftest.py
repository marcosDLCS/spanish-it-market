"""Shared deterministic offline fixtures for Spanish IT Market (sim) tests."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from src.domain import DataSource
from src.ingestion.eurostat import EurostatClient
from src.ingestion.http import OfficialHttpClient
from src.ingestion.ine_api import IneApiClient
from src.ingestion.sepe import SepeClient
from src.services.fetch_service import FetchService

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SEPE_CNO_URL = (
    "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/"
    "sepe_paro_cno11_it.csv"
)
SEPE_CNAE_URL = (
    "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/"
    "sepe_paro_cnae09_it.csv"
)


@pytest.fixture
def fixtures_dir() -> Path:
    """Return the path to schema-faithful offline statistical fixtures."""
    return FIXTURES_DIR


@pytest.fixture
def official_mock_transport() -> httpx.MockTransport:
    """Route official INE, Eurostat, and SEPE HTTPS requests to local fixtures."""

    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        path = request.url.path
        if host == "servicios.ine.es":
            if path.endswith("/65134"):
                return httpx.Response(
                    200, content=(FIXTURES_DIR / "ine_epa_65134.json").read_bytes()
                )
            if path.endswith("/6036"):
                return httpx.Response(
                    200, content=(FIXTURES_DIR / "ine_etcl_6036.json").read_bytes()
                )
            return httpx.Response(200, content=(FIXTURES_DIR / "ine_epa_79281.json").read_bytes())
        if host == "ec.europa.eu" and "isoc_sks_itspt" in path:
            return httpx.Response(
                200, content=(FIXTURES_DIR / "eurostat_isoc_sks_itspt.json").read_bytes()
            )
        if host == "ec.europa.eu" and "isoc_sks_itsps" in path:
            return httpx.Response(
                200, content=(FIXTURES_DIR / "eurostat_isoc_sks_itsps.json").read_bytes()
            )
        if host == "ec.europa.eu" and "lfsa_egan2" in path:
            return httpx.Response(
                200, content=(FIXTURES_DIR / "eurostat_lfsa_egan2.json").read_bytes()
            )
        if host == "ec.europa.eu" and "lc_lci_lev" in path:
            return httpx.Response(
                200, content=(FIXTURES_DIR / "eurostat_lc_lci_lev.json").read_bytes()
            )
        if host == "sede.sepe.gob.es" and path.endswith("sepe_paro_cno11_it.csv"):
            return httpx.Response(
                200, content=(FIXTURES_DIR / "sepe_paro_cno11_it.csv").read_bytes()
            )
        if host == "sede.sepe.gob.es" and path.endswith("sepe_paro_cnae09_it.csv"):
            return httpx.Response(
                200, content=(FIXTURES_DIR / "sepe_paro_cnae09_it.csv").read_bytes()
            )
        return httpx.Response(404)

    return httpx.MockTransport(handler)


@pytest.fixture
def seeded_workspace(
    tmp_path: Path,
    official_mock_transport: httpx.MockTransport,
) -> Path:
    """Populate ``tmp_path/.input/`` via FetchService using offline fixtures."""
    http = OfficialHttpClient(transport=official_mock_transport)
    service = FetchService(
        ine_api_client=IneApiClient(http_client=http),
        eurostat_client=EurostatClient(http_client=http),
        sepe_client=SepeClient(http_client=http),
    )
    service.fetch(
        tmp_path / ".input",
        sources=(DataSource.INE, DataSource.SEPE, DataSource.EUROSTAT),
        window_years=5,
        sepe_urls=(SEPE_CNO_URL, SEPE_CNAE_URL),
    )
    return tmp_path
