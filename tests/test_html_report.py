"""WCAG 2.1 AA, offline self-containment, and storytelling accessibility tests."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from src.curation import MarketCurator
from src.domain import DataSource, TaxonomyScope
from src.ingestion.manifest import ManifestManager
from src.presentation.story.renderer import generate_html_report


def _build_curated(tmp_path: Path) -> object:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    input_dir = tmp_path / ".input"
    manager = ManifestManager(input_dir)

    ict_json = {
        "id": ["unit", "geo", "time"],
        "size": [1, 2, 2],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0}}},
            "geo": {"category": {"index": {"ES": 0, "EU27_2020": 1}}},
            "time": {"category": {"index": {"2024": 0, "2025": 1}}},
        },
        "value": {"0": 4.4, "1": 4.8, "2": 4.8, "3": 5.0},
        "status": {"1": "p", "3": "p"},
    }
    ine_json = [
        {
            "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J).",
            "Data": [
                {"Anyo": 2024, "FK_Periodo": 19, "Valor": 720.0},
                {"Anyo": 2025, "FK_Periodo": 19, "Valor": 760.0, "FK_TipoDato": 2},
            ],
        }
    ]
    m1 = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="eurostat_isoc_sks_itspt.json",
        raw_bytes=json.dumps(ict_json).encode("utf-8"),
        dataset_id="isoc_sks_itspt",
        title="Eurostat ICT",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        retrieved_at=now,
    )
    m2 = manager.write_snapshot(
        source=DataSource.INE,
        filename="ine_table_79281.json",
        raw_bytes=json.dumps(ine_json).encode("utf-8"),
        dataset_id="79281",
        title="INE EPA 79281",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=79281",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281",
        retrieved_at=now,
    )
    manager.save_entries([m1, m2])
    return MarketCurator(window_years=5).curate(input_dir, tmp_path / ".curated")


def test_html_report_zero_external_assets_and_inline_favicon(tmp_path: Path) -> None:
    curated = _build_curated(tmp_path)
    from src.curation.curator import CuratedDataset

    assert isinstance(curated, CuratedDataset)
    html = generate_html_report(curated, lang="en")
    assert '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,' in html
    assert not re.search(r'<script[^>]+src=["\']https?://', html, re.I)
    assert not re.search(r'<link[^>]+href=["\']https?://', html, re.I)
    assert not re.search(r"@import\s+url\(['\"]?https?://", html, re.I)
    assert not re.search(r"url\(['\"]?https?://", html, re.I)


def test_html_report_wcag_controls_landmarks_and_details(tmp_path: Path) -> None:
    curated = _build_curated(tmp_path)
    from src.curation.curator import CuratedDataset

    assert isinstance(curated, CuratedDataset)
    html_en = generate_html_report(curated, lang="en")
    html_es = generate_html_report(curated, lang="es")

    assert '<html lang="en"' in html_en
    assert '<html lang="es"' in html_es
    assert "Mercado laboral TI en 5 años" in html_es

    for token in (
        'class="skip-link"',
        'id="a11y-live"',
        'aria-live="polite"',
        'aria-pressed="true"',
        'class="chapter-nav"',
        'href="#ch1-heading"',
        'href="#ch5-heading"',
        '<details class="data-details">',
        'data-theme="dark"',
        'data-theme="high-contrast"',
        'data-font-scale="sm"',
        'data-font-scale="md"',
        'data-font-scale="lg"',
        'data-font-scale="xl"',
        "@media print",
        "prefers-reduced-motion",
    ):
        assert token in html_en, f"Missing expected WCAG/design token: {token}"

    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", html_en, re.S)
    assert len(svgs) >= 3
    for svg in svgs:
        assert "<title>" in svg
        assert "<desc>" in svg
        assert 'role="img"' in svg

    # All data tables must sit inside responsive .table-wrap containers and never render raw URL text.
    table_count = html_en.count('<table class="data-table">')
    wrapped_count = html_en.count('<div class="table-wrap"><table class="data-table">')
    assert table_count > 0 and table_count == wrapped_count
    assert ".wrap-cell" in html_en
    assert "overflow-wrap: anywhere" in html_en
    assert not re.search(r">https?://[^<]+</a>", html_en)
    assert 'class="ext-link"' in html_en
    assert "ec.europa.eu" in html_en
    assert "www.ine.es" in html_en
