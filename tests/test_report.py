"""Offline tests for 80-column console report, HTML report, inline SVGs, and WCAG invariants."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from src.cli import app
from src.curation import MarketCurator
from src.domain import DataSource, TaxonomyScope
from src.ingestion.manifest import ManifestManager
from src.presentation.console import configure_console
from src.presentation.story.i18n import build_story_i18n
from src.presentation.story.renderer import generate_html_report
from src.presentation.views.report_view import render_console_report

runner = CliRunner()


def _seed_full_input(input_dir: Path) -> None:
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    manager = ManifestManager(input_dir)

    ict_json = {
        "id": ["unit", "geo", "time"],
        "size": [1, 4, 3],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0}}},
            "geo": {"category": {"index": {"ES": 0, "EU27_2020": 1, "DE": 2, "NL": 3}}},
            "time": {"category": {"index": {"2023": 0, "2024": 1, "2025": 2}}},
        },
        "value": {
            "0": 4.2,
            "1": 4.4,
            "2": 4.8,
            "3": 4.6,
            "4": 4.8,
            "5": 5.0,
            "6": 4.9,
            "7": 5.1,
            "8": 5.2,
            "9": 6.8,
            "10": 6.9,
            "11": 7.1,
        },
        "status": {"2": "p", "5": "p"},
    }
    ine_json = [
        {
            "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J).",
            "Data": [
                {"Anyo": 2024, "FK_Periodo": 19, "Valor": 720.0},
                {"Anyo": 2024, "FK_Periodo": 20, "Valor": 735.0},
                {"Anyo": 2025, "FK_Periodo": 19, "Valor": 760.0, "FK_TipoDato": 2},
            ],
        }
    ]
    sepe_csv = (
        "Código mes;CNO;Total Paro Registrado;Total Contratos\n"
        "202501;2711 Analistas de sistemas;1200;400\n"
        "202502;2711 Analistas de sistemas;1150;420\n"
    ).encode("latin-1")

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
    m3 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="paro_cno11_it.csv",
        raw_bytes=sepe_csv,
        dataset_id="paro_cno11_it",
        title="SEPE Datos del Paro CNO-11",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/paro_cno11_it.csv",
        retrieved_at=now,
        transport="local",
    )
    manager.save_entries([m1, m2, m3])


def test_story_i18n_en_es_key_parity() -> None:
    catalog = build_story_i18n("2026.12.005")
    assert set(catalog["en"].keys()) == set(catalog["es"].keys())


def test_html_report_self_contained_accessible_and_sourced(tmp_path: Path) -> None:
    _seed_full_input(tmp_path / ".input")
    curated = MarketCurator(window_years=5).curate(tmp_path / ".input", tmp_path / ".curated")

    html = generate_html_report(curated, lang="en")
    assert "<!DOCTYPE html>" in html
    # Zero external CDN stylesheets or scripts.
    assert not re.search(r'<script[^>]+src=["\']https?://', html, re.I)
    assert not re.search(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']https?://', html, re.I)
    # Themes, font scaling, print styles, reduced motion, ARIA landmarks.
    assert 'data-theme="dark"' in html
    assert 'data-theme="high-contrast"' in html
    assert 'data-font-scale="xl"' in html
    assert "@media print" in html
    assert "prefers-reduced-motion" in html
    assert 'role="banner"' in html
    assert 'role="main"' in html
    assert 'role="contentinfo"' in html
    # Native inline SVGs with accessible title/desc and hollow provisional markers.
    assert html.count("<svg ") >= 4
    assert "<title>" in html and "<desc>" in html
    assert 'fill="var(--bg-surface)"' in html
    # Official citations and dataset IDs present.
    assert "isoc_sks_itspt" in html
    assert "79281" in html
    assert "https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table" in html
    assert "https://www.ine.es/jaxiT3/Tabla.htm?t=79281" in html


def test_console_and_cli_report_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    _seed_full_input(tmp_path / ".input")

    # Direct view call in plain mode.
    configure_console(plain=True)
    curated = MarketCurator(window_years=5).curate(tmp_path / ".input", tmp_path / ".curated")
    render_console_report(curated, lang="es")

    res = runner.invoke(app, ["--plain", "report", "--lang", "es"])
    assert res.exit_code == 0
    assert "4.8%" in res.output
    assert "760.0*" in res.output
    assert "ES" in res.output
    # Sources and URLs are intentionally omitted from console output.
    assert "FUENTES Y TRAZABILIDAD" not in res.output
    assert "SOURCES & PROVENANCE" not in res.output
    assert "https://" not in res.output
    assert "isoc_sks_itspt" not in res.output
    report_file = tmp_path / ".output" / "sim_it_market_report.html"
    assert report_file.is_file()
    html_text = report_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html_text
    assert "isoc_sks_itspt" in html_text
    assert "79281" in html_text


def test_report_clears_previous_output_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    _seed_full_input(tmp_path / ".input")

    out_dir = tmp_path / ".output"
    out_dir.mkdir()
    stale_other = out_dir / "old_report.html"
    stale_default = out_dir / "sim_it_market_report.html"
    stale_other.write_text("old", encoding="utf-8")
    stale_default.write_text("old", encoding="utf-8")

    res_html = runner.invoke(app, ["--plain", "report", "--lang", "en"])
    assert res_html.exit_code == 0
    assert not stale_other.exists()
    assert stale_default.is_file()
    assert "old" != stale_default.read_text(encoding="utf-8")

    res_no_html = runner.invoke(app, ["--plain", "report", "--no-html"])
    assert res_no_html.exit_code == 0
    assert list(out_dir.iterdir()) == []


def test_report_renders_ict_cno_65134_and_sepe_5y_charts_and_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import struct

    from tests.test_xls_reader import _biff_rec, build_synthetic_xls

    monkeypatch.chdir(tmp_path)
    input_dir = tmp_path / ".input"
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    manager = ManifestManager(input_dir)

    ine_65134 = (Path(__file__).parent / "fixtures" / "ine_epa_65134.json").read_bytes()
    m_ine = manager.write_snapshot(
        source=DataSource.INE,
        filename="ine_table_65134.json",
        raw_bytes=ine_65134,
        dataset_id="65134",
        title="INE EPA 65134",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=65134",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134",
        retrieved_at=now,
    )

    def _xls(sheet: str, hdr: str, cno27: float, cno38: float) -> bytes:
        sst = [
            (hdr, False),
            ("27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN", True),
            ("38 TÉC. TECNOLOG. INFORMAC. Y COMUNICACIONES (TIC)", True),
        ]
        cells = [
            _biff_rec(0x00FD, struct.pack("<HHHI", 4, 2, 0, 0)),
            _biff_rec(0x00FD, struct.pack("<HHHI", 9, 0, 0, 1)),
            _biff_rec(0x0203, struct.pack("<HHHd", 9, 2, 0, cno27)),
            _biff_rec(0x00FD, struct.pack("<HHHI", 10, 0, 0, 2)),
            _biff_rec(0x0203, struct.pack("<HHHd", 10, 2, 0, cno38)),
        ]
        return build_synthetic_xls([(sheet, cells)], sst_strings=sst)

    m_u25 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="sepe_empleo_2025_12.xls",
        raw_bytes=_xls("1.3", "PARADOS", 15000.0, 29000.0),
        dataset_id="sepe_empleo_2025_12",
        title="SEPE Empleo 2025-12",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2025/diciembre.html",
        api_url="https://www.sepe.es/files/2025/ESTADISTICA-DE-EMPLEO.xls",
        retrieved_at=now,
    )
    m_u26 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="sepe_empleo_2026_11.xls",
        raw_bytes=_xls("1.3", "PARADOS", 16463.0, 29990.0),
        dataset_id="sepe_empleo_2026_11",
        title="SEPE Empleo 2026-11",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2026/noviembre.html",
        api_url="https://www.sepe.es/files/2026/ESTAD-STICA_DE_EMPLEO.xls",
        retrieved_at=now,
    )
    m_c25 = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="sepe_contratos_2025_12.xls",
        raw_bytes=_xls("2.3A", "TOTAL", 54596.0, 181379.0),
        dataset_id="sepe_contratos_2025_12",
        title="SEPE Contratos 2025-12",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        official_url="https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/contratos/estadisticas-nuevas/2025/diciembre.html",
        api_url="https://www.sepe.es/files/2025/ESTADISTICA_DE_CONTRATOS_ACUM.xls",
        retrieved_at=now,
    )
    manager.save_entries([m_ine, m_u25, m_u26, m_c25])

    res = runner.invoke(app, ["--plain", "report", "--lang", "es"])
    assert res.exit_code == 0, res.output
    assert "780.4k" in res.output
    assert "46,453*" in res.output
    assert "235,975" in res.output
    assert "CNO 27 (Prof. TI)" in res.output
    assert "CNO 38 (Téc. TIC)" in res.output

    html = (tmp_path / ".output" / "sim_it_market_report.html").read_text(encoding="utf-8")
    assert "65134" in html
    assert "780.4k" in html
    assert "46,453*" in html
    assert "235,975" in html
    assert "CNO-11 27 · ISCO-08 25" in html
    assert "CNO-11 38 · ISCO-08 35" in html
    assert "Profesionales de las tecnologías de la información" in html
    assert "Técnicos de las tecnologías de la información y las comunicaciones (TIC)" in html
    # Incomplete bars use diagonal hatch patterns with clean solid strokes (never dashed boxes).
    assert '<pattern id="pat-inc-annual-' in html
    assert not re.search(r"<rect\b[^>]*stroke-dasharray=", html)
    assert not re.search(r"<h3[^>]*>sepe_", html)
    assert 'data-i18n="details_ch3_ict"' in html
    assert 'data-i18n="details_ch4_unemp"' in html
    assert 'data-i18n="details_ch4_contracts"' in html


def test_shared_number_and_signed_formatters() -> None:
    from src.presentation.views.common import format_number, format_signed

    assert format_number(None) == "—"
    assert format_number(1234.56, 1, "k") == "1,234.6k"
    assert format_number(46453.0, 0) == "46,453"
    assert format_signed(None) == "—"
    assert format_signed(1.25, 2, " pp") == "+1.25 pp"
    assert format_signed(-0.4, 2, " pp") == "-0.40 pp"
    assert format_signed(0.0, 1, "%") == "0.0%"
