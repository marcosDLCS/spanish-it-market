"""Offline tests for SEPE Datos del Paro CSV/XLSX parser and downloader."""

from __future__ import annotations

import io
from pathlib import Path

import httpx
import openpyxl

from src.domain import PeriodStatus, TaxonomyScope
from src.ingestion.http import OfficialHttpClient
from src.ingestion.sepe import SepeClient


def test_sepe_local_csv_latin1_banner_and_cno_filter(tmp_path: Path) -> None:
    sepe_dir = tmp_path / "sepe"
    sepe_dir.mkdir(parents=True)
    csv_content = (
        "SEPE Estadísticas - Paro registrado por ocupación\n"
        "\n"
        "Código mes;CNO;Total Paro Registrado;Total Contratos\n"
        "202501;2711 Analistas de sistemas;1200;400\n"
        "202501;2721 Diseñadores y administradores de bases de datos;300;100\n"
        "202501;5110 Cocineros;9999;8888\n"
        "202502;3812 Técnicos en redes;500;200\n"
    )
    (sepe_dir / "paro_cno11_it.csv").write_bytes(csv_content.encode("latin-1"))

    client = SepeClient()
    results = client.ingest_local_files(tmp_path, window_years=5)
    assert len(results) == 1
    meta, indicators = results[0]
    assert meta.taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
    assert meta.transport == "local"

    unemp = next(i for i in indicators if "paro_registrado" in i.indicator_id)
    assert [(p.period, p.value) for p in unemp.points] == [("2025-01", 1500.0), ("2025-02", 500.0)]
    # Only 2 months present in 2025 -> marked INCOMPLETE.
    assert all(p.status is PeriodStatus.INCOMPLETE for p in unemp.points)


def test_sepe_remote_xlsx_cnae_filter(tmp_path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["Mes", "CNAE", "Paro", "Contratos"])
    ws.append(["2025-01", "6201 Programación informática", 4200, 950])
    ws.append(["2025-01", "6311 Proceso de datos", 800, 250])
    ws.append(["2025-01", "5610 Restaurantes", 50000, 12000])
    buffer = io.BytesIO()
    wb.save(buffer)
    xlsx_bytes = buffer.getvalue()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=xlsx_bytes)

    client = SepeClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    url = "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/paro_cnae_2025.xlsx"
    results = client.fetch_from_urls(tmp_path, [url], window_years=5)
    assert len(results) == 1
    meta, indicators = results[0]
    assert meta.taxonomy is TaxonomyScope.IT_SECTOR_NACE_J62
    assert (tmp_path / meta.local_path).read_bytes() == xlsx_bytes

    unemp = next(i for i in indicators if "paro_registrado" in i.indicator_id)
    assert unemp.points[0].value == 5000.0
    contracts = next(i for i in indicators if "contratos_registrados" in i.indicator_id)
    assert contracts.points[0].value == 1200.0


def test_sepe_real_ae_csv_schema_and_catalog_discovery(tmp_path: Path) -> None:
    dem_csv = (
        '"AA.EE. División";;"Indicadores";"Dem. Parados Hombres";"Dem. Parados Mujeres";'
        '"Dem. Parados Jóvenes < 30 Años";"Dem. Parados <= 3 meses"\n'
        '"62";"Programación, consultoría y otras actividades relacionadas con la informática";;'
        '"15.792";"9.852";"4.047";"190"\n'
        '"63";"Infraestructura informática, tratamiento de datos, hosting";;'
        '"1.917";"2.033";"683";"29"\n'
        '"56";"Servicios de comidas y bebidas";;"50.000";"60.000";"20.000";"500"\n'
    ).encode("latin-1")
    con_csv = (
        '"AA.EE. División";;"Indicadores";"EST: Contratos Hombres";"EST: Contratos Mujeres";'
        '"EST: Contratos Indefinidos";"EST: Contratos Temporales"\n'
        '"62";"Programación, consultoría y otras actividades relacionadas con la informática";;'
        '"5.407";"2.786";"7.055";"1.138"\n'
        '"63";"Infraestructura informática, tratamiento de datos, hosting";;'
        '"689";"720";"835";"574"\n'
    ).encode("latin-1")
    dem_url = (
        "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/"
        "Demandantes_empleo_por_AE_202611_csv.csv"
    )
    con_url = (
        "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/"
        "Contratos_registrados_por_AE_202611_csv.csv"
    )
    catalog_json = {
        "result": {
            "items": [
                {
                    "title": [{"_value": "Demandantes de empleo por actividad económica"}],
                    "distribution": [{"accessURL": dem_url}],
                },
                {
                    "title": [{"_value": "Contratos registrados por actividad economica"}],
                    "distribution": [{"accessURL": con_url}],
                },
                {
                    "title": [{"_value": "Gasto en prestaciones por desempleo"}],
                    "distribution": [{"accessURL": "https://sede.sepe.gob.es/ignore.csv"}],
                },
            ]
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "datos.gob.es":
            assert request.headers.get("accept") == "application/json"
            return httpx.Response(200, json=catalog_json)
        if "Demandantes_empleo_por_AE" in request.url.path:
            return httpx.Response(200, content=dem_csv)
        return httpx.Response(200, content=con_csv)

    client = SepeClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    discovered = client.discover_official_ae_csv_urls(window_years=5)
    assert discovered == sorted([dem_url, con_url])

    results = client.fetch_from_urls(tmp_path, discovered, window_years=5)
    assert len(results) == 2
    by_id = {m.dataset_id: inds for m, inds in results}
    dem_ind = by_id["demandantes_empleo_por_ae_202611_csv"][0]
    assert dem_ind.points[0].period == "2026-11"
    # 15792 + 9852 + 1917 + 2033 = 29594
    assert dem_ind.points[0].value == 29594.0

    con_ind = by_id["contratos_registrados_por_ae_202611_csv"][0]
    assert con_ind.points[0].period == "2026-11"
    # 5407 + 2786 + 689 + 720 = 9602
    assert con_ind.points[0].value == 9602.0


def test_sepe_occupation_xls_discovery_and_biff8_parsing(tmp_path: Path) -> None:
    import struct

    from tests.test_xls_reader import _biff_rec, build_synthetic_xls

    empleo_sst = [
        ("TOTAL", False),
        ("PARADOS", False),
        ("27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN", True),
        ("38 TÉC. TECNOLOG. INFORMAC. Y COMUNICACIONES (TIC)", True),
        ("27 FABRICACIÓN DE MATERIAL Y EQUIPO ELÉCTRICO", True),
    ]
    empleo_cells = [
        _biff_rec(0x00FD, struct.pack("<HHHI", 6, 2, 0, 0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 6, 3, 0, 1)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 10, 1, 0, 2)),
        _biff_rec(0x0203, struct.pack("<HHHd", 10, 3, 0, 16463.0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 11, 1, 0, 3)),
        _biff_rec(0x0203, struct.pack("<HHHd", 11, 3, 0, 29990.0)),
        # CNAE-like distractor row with code 27 must be ignored.
        _biff_rec(0x00FD, struct.pack("<HHHI", 12, 1, 0, 4)),
        _biff_rec(0x0203, struct.pack("<HHHd", 12, 3, 0, 99999.0)),
    ]
    empleo_xls = build_synthetic_xls([("1.3", empleo_cells)], sst_strings=empleo_sst)

    contratos_sst = [
        ("ESTADÍSTICA DE CONTRATOS TOTAL", False),
        ("TOTAL", False),
        ("TOTAL CONTRATOS INICIALES", False),
        ("27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN", True),
        ("38 TÉC. TECNOLOG. INFORMAC. Y COMUNICACIONES (TIC)", True),
    ]
    contratos_cells = [
        _biff_rec(0x00FD, struct.pack("<HHHI", 0, 0, 0, 0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 4, 2, 0, 1)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 4, 3, 0, 2)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 8, 0, 0, 3)),
        _biff_rec(0x0203, struct.pack("<HHHd", 8, 2, 0, 54596.0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 9, 0, 0, 4)),
        _biff_rec(0x0203, struct.pack("<HHHd", 9, 2, 0, 181379.0)),
    ]
    contratos_xls = build_synthetic_xls([("2.3A", contratos_cells)], sst_strings=contratos_sst)

    empleo_index_html = (
        '<a href="/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2024/diciembre.html">Dic 24</a>'
        '<a href="/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2025/diciembre.html">Dic 25</a>'
        '<a href="/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2026/octubre.html">Oct 26</a>'
        '<a href="/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/2026/noviembre.html">Nov 26</a>'
    )
    contratos_index_html = '<a href="/HomeSepe/que-es-el-sepe/estadisticas/contratos/estadisticas-nuevas/2025/diciembre.html">Dic 25</a>'

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/empleo/estadisticas-nuevas.html"):
            return httpx.Response(200, text=empleo_index_html)
        if path.endswith("/contratos/estadisticas-nuevas.html"):
            return httpx.Response(200, text=contratos_index_html)
        if path.endswith("/empleo/estadisticas-nuevas/2025/diciembre.html"):
            return httpx.Response(200, text='<a href="/files/ESTADISTICA-DE-EMPLEO.xls">XLS</a>')
        if path.endswith("/empleo/estadisticas-nuevas/2026/noviembre.html"):
            return httpx.Response(200, text='<a href="/files/ESTAD-STICA_DE_EMPLEO.xls">XLS</a>')
        if path.endswith("/contratos/estadisticas-nuevas/2025/diciembre.html"):
            return httpx.Response(
                200, text='<a href="/files/ESTADISTICA_DE_CONTRATOS_ACUM.xls">XLS</a>'
            )
        if path.endswith("ESTADISTICA-DE-EMPLEO.xls") or path.endswith("ESTAD-STICA_DE_EMPLEO.xls"):
            return httpx.Response(200, content=empleo_xls)
        if path.endswith("ESTADISTICA_DE_CONTRATOS_ACUM.xls"):
            return httpx.Response(200, content=contratos_xls)
        return httpx.Response(404)

    client = SepeClient(http_client=OfficialHttpClient(transport=httpx.MockTransport(handler)))
    refs = client.discover_official_occupation_xls_urls(window_years=1)
    assert [(r.kind, r.year, r.month) for r in refs] == [
        ("contratos", 2025, 12),
        ("empleo", 2025, 12),
        ("empleo", 2026, 11),
    ]

    results = client.fetch_occupation_workbooks(tmp_path, refs)
    assert len(results) == 3
    by_id = {m.dataset_id: inds for m, inds in results}

    # December 2025 unemployment is FINAL; November 2026 is INCOMPLETE.
    unemp_2025 = next(
        i for i in by_id["sepe_empleo_2025_12"] if i.indicator_id.endswith("_paro_registrado")
    )
    assert unemp_2025.points[0].value == 46453.0
    assert unemp_2025.points[0].status is PeriodStatus.FINAL

    unemp_2026 = next(
        i for i in by_id["sepe_empleo_2026_11"] if i.indicator_id.endswith("_paro_registrado")
    )
    assert unemp_2026.points[0].value == 46453.0
    assert unemp_2026.points[0].status is PeriodStatus.INCOMPLETE

    con_2025 = next(
        i
        for i in by_id["sepe_contratos_2025_12"]
        if i.indicator_id.endswith("_contratos_registrados")
    )
    assert con_2025.points[0].value == 235975.0
    assert con_2025.points[0].status is PeriodStatus.FINAL


def test_official_http_client_reuses_single_client_in_context() -> None:
    http = OfficialHttpClient(transport=httpx.MockTransport(lambda req: httpx.Response(200)))
    created_ids: list[int] = []
    orig_build = http._build_client

    def tracking_build() -> httpx.Client:
        c = orig_build()
        created_ids.append(id(c))
        return c

    http._build_client = tracking_build  # type: ignore[method-assign]
    with http:
        http.get("https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134")
        http.get("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan2")
    assert len(created_ids) == 1
    assert http._shared_client is None


def test_sepe_parallel_fetch_preserves_order_and_propagates_errors(tmp_path: Path) -> None:
    import struct

    import pytest

    from src.domain.exceptions import IngestionError
    from src.ingestion.sepe import SepeOccupationWorkbookRef
    from tests.test_xls_reader import _biff_rec, build_synthetic_xls

    sst = [
        ("TOTAL", False),
        ("PARADOS", False),
        ("27 PROF. TECNOLOGÍAS DE LA INFORMACIÓN", True),
        ("38 TÉC. TECNOLOG. INFORMAC. Y COMUNICACIONES (TIC)", True),
    ]
    cells = [
        _biff_rec(0x00FD, struct.pack("<HHHI", 6, 2, 0, 0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 6, 3, 0, 1)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 10, 1, 0, 2)),
        _biff_rec(0x0203, struct.pack("<HHHd", 10, 3, 0, 100.0)),
        _biff_rec(0x00FD, struct.pack("<HHHI", 11, 1, 0, 3)),
        _biff_rec(0x0203, struct.pack("<HHHd", 11, 3, 0, 200.0)),
    ]
    xls_bytes = build_synthetic_xls([("1.3", cells)], sst_strings=sst)

    refs = [
        SepeOccupationWorkbookRef(
            kind="empleo",
            year=yr,
            month=12,
            page_url=f"https://www.sepe.es/p/{yr}.html",
            xls_url=f"https://www.sepe.es/f/{yr}.xls",
        )
        for yr in (2022, 2023, 2024, 2025)
    ]

    ok_client = SepeClient(
        http_client=OfficialHttpClient(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, content=xls_bytes))
        )
    )
    results = ok_client.fetch_occupation_workbooks(tmp_path, refs, max_workers=4)
    assert [m.dataset_id for m, _ in results] == [
        "sepe_empleo_2022_12",
        "sepe_empleo_2023_12",
        "sepe_empleo_2024_12",
        "sepe_empleo_2025_12",
    ]

    def fail_handler(request: httpx.Request) -> httpx.Response:
        if "2024.xls" in request.url.path:
            return httpx.Response(404)
        return httpx.Response(200, content=xls_bytes)

    fail_client = SepeClient(
        http_client=OfficialHttpClient(transport=httpx.MockTransport(fail_handler))
    )
    with pytest.raises(IngestionError, match="404"):
        fail_client.fetch_occupation_workbooks(tmp_path / "fail", refs, max_workers=4)
