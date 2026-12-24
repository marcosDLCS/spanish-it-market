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
    assert "El mercado laboral TI en España frente a Europa" in html_es
    # Editorial broadsheet design tokens & data-backed chapter takeaways.
    assert "#f6f1e7" in html_en
    assert "--font-serif" in html_en
    assert 'class="masthead-meta"' in html_en
    assert 'class="takeaway"' in html_en
    assert "ICT specialists accounted for 4.8%" in html_en
    assert "Los especialistas TIC representaron el 4.8%" in html_es
    assert "ES 4.8%" in html_en
    assert "EU-27 5.0%" in html_en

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


def test_html_report_humanizes_sepe_monthly_headings_and_avoids_dashed_bars(
    tmp_path: Path,
) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    input_dir = tmp_path / ".input"
    manager = ManifestManager(input_dir)
    sepe_cnae_csv = (
        '"AA.EE. División";;"Indicadores";"EST: Contratos Hombres";"EST: Contratos Mujeres"\n'
        '"62";"Programación informática";;"500";"300"\n'
    ).encode("latin-1")
    sepe_cno_csv = (
        "Código mes;CNO;Total Paro Registrado\n202611;2711 Analistas de sistemas;1200\n"
    ).encode("latin-1")
    m1 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="Contratos_registrados_por_AE_202611_csv.csv",
        raw_bytes=sepe_cnae_csv,
        dataset_id="contratos_registrados_por_ae_202611_csv",
        title="SEPE AE 2026-11",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Contratos_registrados_por_AE_202611_csv.csv",
        retrieved_at=now,
    )
    m2 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="paro_cno11_it.csv",
        raw_bytes=sepe_cno_csv,
        dataset_id="paro_cno11_it",
        title="SEPE CNO-11",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/paro_cno11_it.csv",
        retrieved_at=now,
    )
    manager.save_entries([m1, m2])
    curated = MarketCurator(window_years=5).curate(input_dir, tmp_path / ".curated")

    html_es = generate_html_report(curated, lang="es")
    assert not re.search(r">[^<]*sepe_cnae09_contratos_registrados", html_es)
    assert not re.search(r">[^<]*sepe_cno11_paro_registrado", html_es)
    assert not re.search(r"<h3[^>]*>sepe_", html_es)
    assert "Contratos Registrados — Sector TI (CNAE-09 62–63, mensual)" in html_es
    assert "Paro Registrado — Ocupaciones TIC (CNO-11, mensual)" in html_es
    assert '<pattern id="pat-inc-monthly-' in html_es
    assert not re.search(r"<rect\b[^>]*stroke-dasharray=", html_es)
    assert "TAXONOMY:" not in html_es
    assert "TAXONOMÍA:" not in html_es


def test_html_report_updates_document_title_on_language_switch(tmp_path: Path) -> None:
    curated = _build_curated(tmp_path)
    from src.curation.curator import CuratedDataset

    assert isinstance(curated, CuratedDataset)
    html_en = generate_html_report(curated, lang="en")
    html_es = generate_html_report(curated, lang="es")

    assert (
        '<title data-i18n="hero_title">Spain&#x27;s IT Labour Market Against Europe</title>'
        in html_en
    )
    assert (
        '<title data-i18n="hero_title">El mercado laboral TI en España frente a Europa</title>'
        in html_es
    )
    assert "if (dict.hero_title !== undefined) document.title = dict.hero_title;" in html_en


def test_html_report_escapes_adversarial_xss_payloads(tmp_path: Path) -> None:
    from dataclasses import replace

    from src.curation.curator import CuratedDataset
    from src.domain.models import ProvenanceManifest

    curated = _build_curated(tmp_path)
    assert isinstance(curated, CuratedDataset)

    payload = '<script>alert(1)</script></script><svg onload="alert(2)">'
    poisoned_entries = tuple(
        replace(entry, dataset_id=payload, title=payload) for entry in curated.manifest.entries
    )
    poisoned = replace(
        curated,
        manifest=ProvenanceManifest(
            schema_version=curated.manifest.schema_version,
            generated_at=curated.manifest.generated_at,
            entries=poisoned_entries,
        ),
    )
    html = generate_html_report(poisoned, lang="en")
    assert "<script>alert(1)</script>" not in html
    assert '<svg onload="alert(2)">' not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_html_report_persists_preferences_auto_theme_and_keyboard_tooltips(
    tmp_path: Path,
) -> None:
    from src.curation.curator import CuratedDataset

    curated = _build_curated(tmp_path)
    assert isinstance(curated, CuratedDataset)
    html = generate_html_report(curated, lang="en")

    assert "prefers-color-scheme: dark" in html
    assert "window.localStorage" in html
    assert "sim_lang" in html
    assert "sim_theme" in html
    assert "sim_font_scale" in html
    assert "catch (_)" in html
    assert 'id="chart-tooltip" class="chart-tooltip" role="tooltip" hidden' in html
    assert 'class="chart-point" tabindex="0" role="img"' in html
    assert "data-tooltip=" in html
    assert ".chart-point:focus-visible" in html
    assert "evt.key === 'Escape'" in html


def test_gender_gap_curation_and_html_section_with_unique_svg_ids(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    input_dir = tmp_path / ".input"
    manager = ManifestManager(input_dir)
    sex_bytes = Path("tests/fixtures/eurostat_isoc_sks_itsps.json").read_bytes()
    ict_bytes = Path("tests/fixtures/eurostat_isoc_sks_itspt.json").read_bytes()

    m1 = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="eurostat_isoc_sks_itspt.json",
        raw_bytes=ict_bytes,
        dataset_id="isoc_sks_itspt",
        title="Eurostat ICT",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        retrieved_at=now,
    )
    m2 = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="eurostat_isoc_sks_itsps.json",
        raw_bytes=sex_bytes,
        dataset_id="isoc_sks_itsps",
        title="Eurostat ICT by sex",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itsps/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itsps",
        retrieved_at=now,
    )
    manager.save_entries([m1, m2])
    curated = MarketCurator(window_years=5).curate(input_dir, tmp_path / ".curated")
    assert curated.ict_female_share_spain is not None
    assert curated.ict_female_share_spain.latest_value == 19.8
    assert curated.ict_female_share_ranking is not None
    assert curated.ict_female_share_ranking.spain_rank == 3

    html_en = generate_html_report(curated, lang="en")
    html_es = generate_html_report(curated, lang="es")
    assert 'id="gender-heading"' in html_en
    assert "Gender Gap in ICT Specialists" in html_en
    assert "Brecha de género en especialistas TIC" in html_es
    assert "Women represented 19.8% of ICT specialists in Spain" in html_en
    assert "Las mujeres representaron el 19.8%" in html_es
    grad_ids = re.findall(r'<linearGradient id="([^"]+)"', html_en)
    assert len(grad_ids) == len(set(grad_ids)) and len(grad_ids) >= 2


def test_labour_cost_chapter_nace_scope_and_bilingual_caveats(tmp_path: Path) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    input_dir = tmp_path / ".input"
    manager = ManifestManager(input_dir)
    m1 = manager.write_snapshot(
        source=DataSource.EUROSTAT,
        filename="eurostat_lc_lci_lev.json",
        raw_bytes=Path("tests/fixtures/eurostat_lc_lci_lev.json").read_bytes(),
        dataset_id="lc_lci_lev",
        title="Eurostat Labour Cost",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/lc_lci_lev/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lc_lci_lev",
        retrieved_at=now,
    )
    m2 = manager.write_snapshot(
        source=DataSource.INE,
        filename="ine_table_6036.json",
        raw_bytes=Path("tests/fixtures/ine_etcl_6036.json").read_bytes(),
        dataset_id="6036",
        title="INE ETCL 6036",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=6036",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/6036",
        retrieved_at=now,
    )
    manager.save_entries([m1, m2])
    curated = MarketCurator(window_years=5).curate(input_dir, tmp_path / ".curated")
    assert curated.sector_labour_cost_spain is not None
    assert curated.sector_labour_cost_spain.latest_value == 37.5
    assert curated.sector_ine_etcl_total is not None
    assert curated.sector_ine_etcl_wage is not None

    html_en = generate_html_report(curated, lang="en")
    html_es = generate_html_report(curated, lang="es")
    assert 'id="cost-heading"' in html_en
    assert "not PPS-adjusted" in html_en
    assert "sin ajuste PPA" in html_es
    assert "37.5 €/h" in html_en
    assert "INE ETCL 6036" in html_en
