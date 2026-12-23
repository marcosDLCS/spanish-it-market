"""Offline tests for curation metrics, EU-27 ranking, and MarketCurator exports."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.curation import (
    MarketCurator,
    compute_annual_series_summary,
    compute_cagr_pct,
    compute_eu27_ranking,
    compute_sepe_monthly_evolution,
    compute_yoy_pct,
)
from src.domain import (
    EU27_MEMBER_CODES,
    CurationError,
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
    TimeSeriesPoint,
)
from src.ingestion.manifest import ManifestManager


def _pt(
    year: int,
    geo: str,
    val: float | None,
    *,
    status: PeriodStatus = PeriodStatus.FINAL,
    unit: str = "PC_EMP",
    subperiod: int | None = None,
    freq: PeriodFrequency = PeriodFrequency.ANNUAL,
    taxonomy: TaxonomyScope = TaxonomyScope.ICT_SPECIALISTS_ISCO,
) -> TimeSeriesPoint:
    period = (
        f"{year}-{subperiod:02d}" if freq is PeriodFrequency.MONTHLY and subperiod else str(year)
    )
    return TimeSeriesPoint(
        period=period,
        year=year,
        subperiod=subperiod,
        frequency=freq,
        geo=geo,
        value=val,
        unit=unit,
        status=status,
        taxonomy=taxonomy,
    )


def test_yoy_excludes_provisional_incomplete_and_zero() -> None:
    p_prev = _pt(2024, "ES", 4.0)
    p_curr = _pt(2025, "ES", 5.0)
    p_prov = _pt(2025, "ES", 5.0, status=PeriodStatus.PROVISIONAL)
    p_inc = _pt(2025, "ES", 5.0, status=PeriodStatus.INCOMPLETE)
    p_zero = _pt(2024, "ES", 0.0)

    assert compute_yoy_pct(p_curr, p_prev) == 25.0
    assert compute_yoy_pct(p_prov, p_prev) is None
    assert compute_yoy_pct(p_inc, p_prev) is None
    assert compute_yoy_pct(p_curr, p_zero) is None


def test_cagr_and_annual_summary_use_final_only() -> None:
    assert compute_cagr_pct(100.0, 121.0, 2) == 10.0
    assert compute_cagr_pct(0.0, 121.0, 2) is None

    points = [
        _pt(2021, "ES", 3.8),
        _pt(2022, "ES", 4.0),
        _pt(2023, "ES", 4.2),
        _pt(2024, "ES", 4.4),
        _pt(2025, "ES", 5.0, status=PeriodStatus.PROVISIONAL),
    ]
    summary = compute_annual_series_summary(points, "ES")
    assert summary.latest_value == 5.0
    assert summary.latest_status is PeriodStatus.PROVISIONAL
    assert summary.latest_final_year == 2024
    # YoY computed strictly on 2024 vs 2023 (not provisional 2025).
    assert summary.yoy_pct == round(((4.4 - 4.2) / 4.2) * 100.0, 2)
    assert summary.cagr_pct == compute_cagr_pct(3.8, 4.4, 3)


def test_eu27_ranking_ranks_only_27_member_states_including_el() -> None:
    points: list[TimeSeriesPoint] = []
    for idx, code in enumerate(EU27_MEMBER_CODES):
        # Assign descending distinct scores except Spain at 4.5.
        val = 4.5 if code == "ES" else round(2.0 + (idx * 0.2), 2)
        points.append(_pt(2025, code, val))
    # Aggregate must NOT be counted as a ranked country.
    points.append(_pt(2025, "EU27_2020", 5.0))

    ranking = compute_eu27_ranking(points, target_year=2025)
    assert ranking.total_countries == 27
    assert any(code == "EL" for _, code, _, _ in ranking.full_ranking)
    assert all(code != "EU27_2020" for _, code, _, _ in ranking.full_ranking)
    assert ranking.spain_minus_eu27 == -0.5
    assert ranking.spain_rank is not None
    # Verify exact benchmark order starts with ES, EU27_2020.
    assert ranking.benchmarks[0].geo == "ES"
    assert ranking.benchmarks[1].geo == "EU27_2020"


def test_sepe_monthly_evolution_separates_incomplete_years() -> None:
    points = [
        _pt(2024, "ES", 100.0, subperiod=m, freq=PeriodFrequency.MONTHLY, unit="PERSONS")
        for m in range(1, 13)
    ] + [
        _pt(
            2025,
            "ES",
            110.0,
            subperiod=m,
            freq=PeriodFrequency.MONTHLY,
            unit="PERSONS",
            status=PeriodStatus.INCOMPLETE,
        )
        for m in range(1, 4)
    ]
    summary = compute_sepe_monthly_evolution("paro_cno", points)
    assert summary.complete_annual_totals == ((2024, 1200.0),)
    assert summary.incomplete_years == (2025,)


def test_market_curator_exports_separate_taxonomies_and_blocks_tamper(tmp_path: Path) -> None:
    input_dir = tmp_path / ".input"
    curated_dir = tmp_path / ".curated"
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    manager = ManifestManager(input_dir)

    ict_json = {
        "id": ["unit", "geo", "time"],
        "size": [1, 2, 2],
        "dimension": {
            "unit": {"category": {"index": {"PC_EMP": 0}}},
            "geo": {"category": {"index": {"ES": 0, "EU27_2020": 1}}},
            "time": {"category": {"index": {"2024": 0, "2025": 1}}},
        },
        "value": {"0": 4.4, "1": 4.7, "2": 4.8, "3": 5.0},
    }
    ine_json = [
        {
            "Nombre": "Total Nacional. Ambos sexos. Información y comunicaciones (Sección J).",
            "Data": [
                {"Anyo": 2024, "FK_Periodo": 19, "Valor": 720.0},
                {"Anyo": 2025, "FK_Periodo": 19, "Valor": 760.0},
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

    curated = MarketCurator(window_years=5).curate(input_dir, curated_dir)
    assert len(curated.ict_specialists_indicators) == 1
    assert len(curated.it_sector_indicators) == 1
    assert (curated_dir / "curated_dataset.json").is_file()
    assert (curated_dir / "ict_specialists_isco.csv").is_file()
    assert (curated_dir / "it_sector_nace_j62.csv").is_file()

    # Tampered snapshot must be rejected.
    (input_dir / m1.local_path).write_bytes(b'{"bad": true}')
    with pytest.raises(CurationError, match="mismatch"):
        MarketCurator().curate(input_dir, curated_dir)


def test_market_curator_merges_monthly_sepe_files_and_prefers_secj(tmp_path: Path) -> None:
    input_dir = tmp_path / ".input"
    curated_dir = tmp_path / ".curated"
    now = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    manager = ManifestManager(input_dir)

    ine_json = [
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Programación, consultoría y otras actividades relacionadas con la informática. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 563.4}],
        },
        {
            "Nombre": "Ocupados. Total Nacional. Ambos sexos. Información y comunicaciones. Valor absoluto.",
            "Data": [{"Anyo": 2026, "FK_Periodo": 21, "Valor": 822.2}],
        },
    ]
    sepe_oct = (
        '"AA.EE. División";;"Indicadores";"Dem. Parados Hombres";"Dem. Parados Mujeres"\n'
        '"62";"Programación";;"100";"50"\n'
    ).encode("latin-1")
    sepe_nov = (
        '"AA.EE. División";;"Indicadores";"Dem. Parados Hombres";"Dem. Parados Mujeres"\n'
        '"62";"Programación";;"120";"60"\n'
    ).encode("latin-1")

    m_ine = manager.write_snapshot(
        source=DataSource.INE,
        filename="ine_table_65123.json",
        raw_bytes=json.dumps(ine_json).encode("utf-8"),
        dataset_id="65123",
        title="INE EPA 65123",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=65123",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65123",
        retrieved_at=now,
    )
    m_oct = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="Demandantes_empleo_por_AE_202610_csv.csv",
        raw_bytes=sepe_oct,
        dataset_id="demandantes_empleo_por_ae_202610_csv",
        title="SEPE AE 2026-10",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Demandantes_empleo_por_AE_202610_csv.csv",
        retrieved_at=now,
    )
    m_nov = manager.write_snapshot(
        source=DataSource.SEPE,
        filename="Demandantes_empleo_por_AE_202611_csv.csv",
        raw_bytes=sepe_nov,
        dataset_id="demandantes_empleo_por_ae_202611_csv",
        title="SEPE AE 2026-11",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Demandantes_empleo_por_AE_202611_csv.csv",
        retrieved_at=now,
    )
    manager.save_entries([m_ine, m_oct, m_nov])

    curated = MarketCurator(window_years=5).curate(input_dir, curated_dir)
    assert curated.sector_ine_quarterly is not None
    # Prefers Section J (822.2) over Division 62 (563.4) even when Div 62 appears first.
    assert curated.sector_ine_quarterly.latest_value == 822.2
    # Two monthly SEPE files merged into one unified series!
    assert len(curated.sepe_cnae_summaries) == 1
    merged = curated.sepe_cnae_summaries[0]
    assert merged.indicator_id == "sepe_cnae09_paro_registrado"
    assert [(p.period, p.value) for p in merged.points] == [("2026-10", 150.0), ("2026-11", 180.0)]
