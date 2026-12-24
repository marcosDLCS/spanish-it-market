"""Official data source taxonomy, benchmark sets, and HTTPS host allowlist."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final
from urllib.parse import urlparse

from src.domain.exceptions import ValidationError


class DataSource(StrEnum):
    """Official statistical source providers supported by sim."""

    INE = "ine"
    SEPE = "sepe"
    EUROSTAT = "eurostat"


class TaxonomyScope(StrEnum):
    """Strict statistical taxonomy separation preventing conflated metrics."""

    ICT_SPECIALISTS_ISCO = "ict_specialists_isco"
    IT_SECTOR_NACE_J62 = "it_sector_nace_j62"


class PeriodFrequency(StrEnum):
    """Temporal granularity of official time-series observations."""

    ANNUAL = "annual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"


class PeriodStatus(StrEnum):
    """Publication completeness status of an observation period."""

    FINAL = "final"
    PROVISIONAL = "provisional"
    INCOMPLETE = "incomplete"


OFFICIAL_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset(
    {
        "servicios.ine.es",
        "www.ine.es",
        "datos.gob.es",
        "sede.sepe.gob.es",
        "www.sepe.es",
        "ec.europa.eu",
    }
)

SPAIN_GEO_CODE: Final[str] = "ES"
EU27_AGGREGATE_CODE: Final[str] = "EU27_2020"
EUROPEAN_PEER_CODES: Final[tuple[str, ...]] = ("DE", "FR", "IT", "NL", "PL", "IE", "SE", "PT")
EU27_MEMBER_CODES: Final[tuple[str, ...]] = (
    "AT",
    "BE",
    "BG",
    "CY",
    "CZ",
    "DE",
    "DK",
    "EE",
    "EL",
    "ES",
    "FI",
    "FR",
    "HR",
    "HU",
    "IE",
    "IT",
    "LT",
    "LU",
    "LV",
    "MT",
    "NL",
    "PL",
    "PT",
    "RO",
    "SE",
    "SI",
    "SK",
)

SEPE_IT_CNO11_PREFIXES: Final[tuple[str, ...]] = ("271", "272", "381", "382")
SEPE_IT_CNO11_SUBGROUPS: Final[tuple[str, ...]] = ("27", "38")
SEPE_IT_CNAE09_DIVISIONS: Final[tuple[str, ...]] = ("62", "63")
SEPE_EMPLEO_INDEX_URL: Final[str] = (
    "https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas.html"
)
SEPE_CONTRATOS_INDEX_URL: Final[str] = (
    "https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/contratos/estadisticas-nuevas.html"
)
SEPE_DATOS_GOB_CATALOG_URL: Final[str] = (
    "https://datos.gob.es/apidata/catalog/dataset/publisher/EA0041513"
)


def validate_official_https_url(url: str) -> str:
    """Validate that a URL uses HTTPS and targets an allowlisted official hostname.

    Raises:
        ValidationError: If the scheme is not HTTPS, the URL has no valid host,
            or the hostname is outside ``OFFICIAL_ALLOWED_HOSTS``.
    """
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme.lower() != "https":
        raise ValidationError(
            f"Official source URL must use HTTPS (got scheme '{parsed.scheme or 'none'}'): {cleaned}"
        )
    if not hostname or hostname not in OFFICIAL_ALLOWED_HOSTS:
        raise ValidationError(
            f"Hostname '{hostname or 'missing'}' is not in the official allowlist: {cleaned}"
        )
    return cleaned


@dataclass(frozen=True)
class DatasetDescriptor:
    """Immutable catalogue entry describing an official statistical dataset."""

    source: DataSource
    dataset_id: str
    title: str
    taxonomy: TaxonomyScope
    frequency: PeriodFrequency
    official_url: str
    api_url: str
    description: str

    def __post_init__(self) -> None:
        validate_official_https_url(self.official_url)
        validate_official_https_url(self.api_url)


OFFICIAL_DATASETS: Final[dict[str, DatasetDescriptor]] = {
    "ine_epa_65134": DatasetDescriptor(
        source=DataSource.INE,
        dataset_id="65134",
        title="INE EPA — Employed persons by sex and occupation (CNO-11 27 & 38 ICT)",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        frequency=PeriodFrequency.QUARTERLY,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=65134",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134",
        description=(
            "Primary 5-year quarterly Labour Force Survey (EPA) employment by CNO-11 occupation "
            "across all economic sectors (subgroups 27 ICT professionals and 38 ICT technicians)."
        ),
    ),
    "ine_epa_65123": DatasetDescriptor(
        source=DataSource.INE,
        dataset_id="65123",
        title="INE EPA — Employed persons by sex and economic activity (CNAE-2009 Section J)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.QUARTERLY,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=65123",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65123",
        description=(
            "Optional quarterly Labour Force Survey (EPA) employment by CNAE-2009 economic "
            "activity branch (Section J: Information and communications / Division 62)."
        ),
    ),
    "ine_epa_79281": DatasetDescriptor(
        source=DataSource.INE,
        dataset_id="79281",
        title="INE EPA — Employed persons by sex and economic activity (CNAE-2025)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.QUARTERLY,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=79281",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/79281",
        description=(
            "Companion CNAE-2025 quarterly Labour Force Survey (EPA) employment table starting in "
            "2026Q1 (telecommunications, programming, consultancy, and IT infrastructure)."
        ),
    ),
    "ine_etcl_6036": DatasetDescriptor(
        source=DataSource.INE,
        dataset_id="6036",
        title="INE ETCL — Effective hourly labour & wage cost (CNAE-09 Section J)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.QUARTERLY,
        official_url="https://www.ine.es/jaxiT3/Tabla.htm?t=6036",
        api_url="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/6036",
        description=(
            "Quarterly Labour Cost Survey (ETCL) effective hourly total labour cost and hourly "
            "wage cost in EUR/hour for Information & Communication enterprises (CNAE-09 Section J)."
        ),
    ),
    "sepe_paro_cno11": DatasetDescriptor(
        source=DataSource.SEPE,
        dataset_id="paro_cno11_it",
        title="SEPE Datos del Paro — ICT occupations across all sectors (CNO-11 27 & 38)",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        frequency=PeriodFrequency.MONTHLY,
        official_url=SEPE_EMPLEO_INDEX_URL,
        api_url=SEPE_CONTRATOS_INDEX_URL,
        description=(
            "Official SEPE statistical workbooks (.xls) reporting registered unemployment (Sheet 1.3) "
            "and cumulative registered contracts (Sheet 2.3A) for CNO-11 ICT subgroups 27 and 38 "
            "across all economic sectors."
        ),
    ),
    "sepe_paro_cnae09": DatasetDescriptor(
        source=DataSource.SEPE,
        dataset_id="paro_cnae09_62_63",
        title="SEPE Datos del Paro — IT sector (CNAE-09 62–63)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.MONTHLY,
        official_url="https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html",
        api_url="https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos",
        description=(
            "Monthly registered unemployment and hiring records filtered to IT economic "
            "activities under CNAE-09 divisions 62 and 63."
        ),
    ),
    "eurostat_isoc_sks_itspt": DatasetDescriptor(
        source=DataSource.EUROSTAT,
        dataset_id="isoc_sks_itspt",
        title="Eurostat — Employed ICT specialists (total and % of employment)",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        frequency=PeriodFrequency.ANNUAL,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt",
        description=(
            "Annual ICT specialists across all industries (ISCO-08) for Spain, EU-27 aggregate, "
            "curated peers, and all 27 EU member states."
        ),
    ),
    "eurostat_isoc_sks_itsps": DatasetDescriptor(
        source=DataSource.EUROSTAT,
        dataset_id="isoc_sks_itsps",
        title="Eurostat — Employed ICT specialists by sex (% and thousands)",
        taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
        frequency=PeriodFrequency.ANNUAL,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itsps/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itsps",
        description=(
            "Annual ICT specialists by sex (ISCO-08) across all industries for Spain, EU-27 "
            "aggregate, curated peers, and all 27 EU member states."
        ),
    ),
    "eurostat_lfsa_egan2": DatasetDescriptor(
        source=DataSource.EUROSTAT,
        dataset_id="lfsa_egan2",
        title="Eurostat — Employment by NACE Rev.2 activity (Section J)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.ANNUAL,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/lfsa_egan2/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan2",
        description=(
            "Annual EU-LFS employment in Information and Communication (NACE Rev.2 Section J) "
            "for Spain, EU-27 aggregate, curated peers, and all 27 EU member states."
        ),
    ),
    "eurostat_lc_lci_lev": DatasetDescriptor(
        source=DataSource.EUROSTAT,
        dataset_id="lc_lci_lev",
        title="Eurostat — Hourly labour cost levels (NACE Rev.2 Section J, EUR/h)",
        taxonomy=TaxonomyScope.IT_SECTOR_NACE_J62,
        frequency=PeriodFrequency.ANNUAL,
        official_url="https://ec.europa.eu/eurostat/databrowser/view/lc_lci_lev/default/table",
        api_url="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lc_lci_lev",
        description=(
            "Annual nominal hourly total labour cost (D1_D4_MD5) and wages & salaries (D11) in "
            "EUR/hour for Information and Communication enterprises (NACE Rev.2 Section J)."
        ),
    ),
}
