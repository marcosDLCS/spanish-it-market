"""Tests for provenance-tagged domain models and taxonomy invariants."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from src.domain import (
    EU27_MEMBER_CODES,
    MANIFEST_SCHEMA_VERSION,
    OFFICIAL_DATASETS,
    DataSource,
    MarketIndicator,
    PeriodFrequency,
    PeriodStatus,
    ProvenanceManifest,
    SourceMetadata,
    TaxonomyScope,
    TimeSeriesPoint,
    ValidationError,
    validate_official_https_url,
)

VALID_SHA = "a" * 64
UTC_NOW = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)


def _sample_metadata(
    taxonomy: TaxonomyScope = TaxonomyScope.ICT_SPECIALISTS_ISCO,
) -> SourceMetadata:
    return SourceMetadata(
        source=DataSource.EUROSTAT,
        dataset_id="isoc_sks_itspt",
        title="Eurostat ICT Specialists",
        taxonomy=taxonomy,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        retrieved_at=UTC_NOW,
        sha256=VALID_SHA,
        local_path="eurostat/eurostat_isoc_sks_itspt.json",
        http_status=200,
    )


def test_eu27_member_codes_uses_el_for_greece() -> None:
    assert len(EU27_MEMBER_CODES) == 27
    assert "EL" in EU27_MEMBER_CODES
    assert "GR" not in EU27_MEMBER_CODES


def test_official_datasets_all_allowlisted() -> None:
    assert len(OFFICIAL_DATASETS) >= 4
    for desc in OFFICIAL_DATASETS.values():
        assert validate_official_https_url(desc.official_url).startswith("https://")
        assert validate_official_https_url(desc.api_url).startswith("https://")


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://ec.europa.eu/eurostat/api/data",
        "https://evil.example.com/data.json",
        "https://servicios.ine.es.evil.com/data",
        "ftp://servicios.ine.es/data",
    ],
)
def test_validate_official_https_url_rejects_untrusted(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        validate_official_https_url(bad_url)


def test_source_metadata_validation_and_roundtrip() -> None:
    meta = _sample_metadata()
    parsed = SourceMetadata.from_dict(meta.to_dict())
    assert parsed == meta

    with pytest.raises(ValidationError):
        SourceMetadata(
            **{**meta.__dict__, "retrieved_at": datetime(2026, 12, 23, 18, 0)}  # naive
        )
    with pytest.raises(ValidationError):
        SourceMetadata(
            **{
                **meta.__dict__,
                "retrieved_at": datetime(2026, 12, 23, 18, 0, tzinfo=timezone(timedelta(hours=1))),
            }
        )
    with pytest.raises(ValidationError):
        SourceMetadata(**{**meta.__dict__, "sha256": "not-a-sha"})
    with pytest.raises(ValidationError):
        SourceMetadata(**{**meta.__dict__, "local_path": "../escape.json"})
    with pytest.raises(ValidationError):
        SourceMetadata(**{**meta.__dict__, "local_path": "/abs/path.json"})


def test_market_indicator_enforces_taxonomy_separation() -> None:
    meta = _sample_metadata(TaxonomyScope.ICT_SPECIALISTS_ISCO)
    valid_point = TimeSeriesPoint(
        period="2025",
        year=2025,
        subperiod=None,
        frequency=PeriodFrequency.ANNUAL,
        geo="ES",
        value=4.8,
        unit="PC_EMP",
        status=PeriodStatus.FINAL,
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
    )
    assert valid_point.is_complete_for_yoy is True

    provisional_point = TimeSeriesPoint(
        period="2026",
        year=2026,
        subperiod=None,
        frequency=PeriodFrequency.ANNUAL,
        geo="ES",
        value=5.1,
        unit="PC_EMP",
        status=PeriodStatus.PROVISIONAL,
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
    )
    assert provisional_point.is_complete_for_yoy is False

    indicator = MarketIndicator(
        indicator_id="ict_share",
        label="ICT specialists (% employment)",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        frequency=PeriodFrequency.ANNUAL,
        unit="PC_EMP",
        points=(valid_point, provisional_point),
        source=meta,
    )
    assert len(indicator.points) == 2

    mixed_point = TimeSeriesPoint(
        period="2025",
        year=2025,
        subperiod=None,
        frequency=PeriodFrequency.ANNUAL,
        geo="ES",
        value=700.0,
        unit="THS_PER",
        status=PeriodStatus.FINAL,
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
    )
    with pytest.raises(ValidationError, match="conflicts"):
        MarketIndicator(
            indicator_id="bad_mix",
            label="Bad mix",
            taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
            frequency=PeriodFrequency.ANNUAL,
            unit="PC_EMP",
            points=(mixed_point,),
            source=meta,
        )


def test_provenance_manifest_roundtrip() -> None:
    manifest = ProvenanceManifest(
        schema_version=MANIFEST_SCHEMA_VERSION,
        generated_at=UTC_NOW,
        entries=(_sample_metadata(),),
    )
    restored = ProvenanceManifest.from_dict(manifest.to_dict())
    assert restored == manifest
