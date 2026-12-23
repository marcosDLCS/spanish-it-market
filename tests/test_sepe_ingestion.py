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
