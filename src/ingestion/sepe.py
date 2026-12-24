"""SEPE Datos del Paro client orchestrating discovery, downloads, and parsing."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from src.domain.exceptions import IngestionError, ValidationError
from src.domain.models import MarketIndicator, SourceMetadata
from src.domain.sources import (
    SEPE_CONTRATOS_INDEX_URL,
    SEPE_DATOS_GOB_CATALOG_URL,
    SEPE_EMPLEO_INDEX_URL,
    DataSource,
    TaxonomyScope,
    validate_official_https_url,
)
from src.ingestion.http import OfficialHttpClient
from src.ingestion.manifest import ManifestManager
from src.ingestion.sepe_discovery import (
    SepeOccupationWorkbookRef,
    extract_dataset_title,
    extract_monthly_pages,
    extract_workbook_xls_url,
    normalize_header,
    select_target_periods,
)
from src.ingestion.sepe_parser import (
    build_monthly_indicators as _build_monthly_indicators,
)
from src.ingestion.sepe_parser import (
    extract_filename_period,
    infer_taxonomy_from_file,
    parse_sepe_occupation_xls,
)

SEPE_OPEN_DATA_PORTAL: Final[str] = (
    "https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html"
)
SEPE_BASE_URL: Final[str] = (
    "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos"
)

__all__ = [
    "SEPE_BASE_URL",
    "SEPE_OPEN_DATA_PORTAL",
    "SepeClient",
    "SepeOccupationWorkbookRef",
    "_build_monthly_indicators",
    "parse_sepe_occupation_xls",
]


class SepeClient:
    """Client for discovering, downloading, and parsing official SEPE Datos del Paro datasets."""

    def __init__(self, http_client: OfficialHttpClient | None = None) -> None:
        self._http = http_client or OfficialHttpClient()

    def discover_official_occupation_xls_urls(
        self,
        *,
        window_years: int = 5,
    ) -> list[SepeOccupationWorkbookRef]:
        """Discover 5-year December + latest YTD official SEPE CNO-11 .xls workbooks."""
        refs: list[SepeOccupationWorkbookRef] = []
        with self._http:
            for kind, index_url in (
                ("empleo", SEPE_EMPLEO_INDEX_URL),
                ("contratos", SEPE_CONTRATOS_INDEX_URL),
            ):
                index_payload = self._http.get(index_url, headers={"Accept": "text/html, */*"})
                index_html = index_payload.content.decode("utf-8", errors="replace")
                pages = extract_monthly_pages(index_html, index_url)
                targets = select_target_periods(list(pages), window_years=window_years)
                page_urls = [(year, month, pages[(year, month)]) for year, month in targets]
                if len(page_urls) <= 1:
                    raw_pages = [
                        (
                            year,
                            month,
                            page_url,
                            self._http.get(page_url, headers={"Accept": "text/html, */*"}).content,
                        )
                        for year, month, page_url in page_urls
                    ]
                else:

                    def _fetch_page(item: tuple[int, int, str]) -> tuple[int, int, str, bytes]:
                        yr, mo, url = item
                        res = self._http.get(url, headers={"Accept": "text/html, */*"})
                        return yr, mo, url, res.content

                    with ThreadPoolExecutor(max_workers=min(4, len(page_urls))) as pool:
                        raw_pages = list(pool.map(_fetch_page, page_urls))

                for year, month, page_url, raw_html in raw_pages:
                    page_html = raw_html.decode("utf-8", errors="replace")
                    xls_url = extract_workbook_xls_url(page_html, page_url, kind)
                    if xls_url is not None:
                        refs.append(
                            SepeOccupationWorkbookRef(
                                kind=kind,
                                year=year,
                                month=month,
                                page_url=page_url,
                                xls_url=xls_url,
                            )
                        )
        refs.sort(key=lambda r: (r.kind, r.year, r.month))
        return refs

    def fetch_occupation_workbooks(
        self,
        input_dir: Path,
        refs: Sequence[SepeOccupationWorkbookRef],
        *,
        max_workers: int = 4,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Download official SEPE .xls occupation workbooks untouched and parse CNO-11 27 & 38.

        Uses a bounded thread pool (max 4 workers) while preserving deterministic ``refs`` order.
        """
        if not refs:
            return []
        bounded_workers = max(1, min(4, max_workers, len(refs)))
        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []

        with self._http:
            if bounded_workers == 1:
                payloads = [
                    self._http.get(ref.xls_url, headers={"Accept": "application/vnd.ms-excel, */*"})
                    for ref in refs
                ]
            else:
                with ThreadPoolExecutor(max_workers=bounded_workers) as pool:
                    payloads = list(
                        pool.map(
                            lambda r: self._http.get(
                                r.xls_url,
                                headers={"Accept": "application/vnd.ms-excel, */*"},
                            ),
                            refs,
                        )
                    )

        for ref, payload in zip(refs, payloads, strict=True):
            filename = f"sepe_{ref.kind}_{ref.year:04d}_{ref.month:02d}.xls"
            dataset_id = Path(filename).stem.lower()
            scope_title = (
                "registered unemployment (Sheet 1.3)"
                if ref.kind == "empleo"
                else "cumulative contracts (Sheet 2.3A)"
            )
            metadata = manifest.write_snapshot(
                source=DataSource.SEPE,
                filename=filename,
                raw_bytes=payload.content,
                dataset_id=dataset_id,
                title=f"SEPE CNO-11 ICT {scope_title} — {ref.year:04d}-{ref.month:02d}",
                taxonomy=TaxonomyScope.ICT_SPECIALISTS_ISCO,
                official_url=ref.page_url,
                api_url=payload.url,
                retrieved_at=payload.retrieved_at,
                http_status=payload.status_code,
                transport="http",
            )
            indicators = parse_sepe_occupation_xls(payload.content, filename, metadata)
            results.append((metadata, indicators))
        return results

    def discover_official_ae_csv_urls(self, *, window_years: int = 5) -> list[str]:
        """Discover monthly SEPE economic-activity CSV URLs from datos.gob.es (EA0041513)."""
        payload = self._http.get(
            SEPE_DATOS_GOB_CATALOG_URL,
            params={"_pageSize": 50},
            headers={"Accept": "application/json"},
        )
        try:
            decoded: object = json.loads(payload.content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise IngestionError(f"Invalid JSON from datos.gob.es SEPE catalog: {exc}") from exc
        if not isinstance(decoded, Mapping):
            return []
        result = decoded.get("result")
        if not isinstance(result, Mapping):
            return []
        items = result.get("items")
        if not isinstance(items, list):
            return []

        discovered: list[tuple[int, str]] = []
        max_year = 0
        for item in items:
            if not isinstance(item, Mapping):
                continue
            title = normalize_header(extract_dataset_title(item))
            if "actividad econ" not in title:
                continue
            dists = item.get("distribution")
            dist_list = (
                [dists]
                if isinstance(dists, Mapping)
                else (dists if isinstance(dists, list) else [])
            )
            for dist in dist_list:
                if not isinstance(dist, Mapping):
                    continue
                raw_url = dist.get("accessURL")
                if not isinstance(raw_url, str) or not raw_url.lower().endswith(".csv"):
                    continue
                try:
                    valid_url = validate_official_https_url(raw_url)
                except ValidationError:
                    continue
                ym = extract_filename_period(Path(valid_url).name)
                year = ym[0] if ym else 0
                max_year = max(max_year, year)
                discovered.append((year, valid_url))

        if not discovered:
            return []
        min_year = max_year - max(window_years, 1) + 1 if max_year > 0 else 0
        return sorted({url for year, url in discovered if year == 0 or year >= min_year})

    def fetch_from_urls(
        self,
        input_dir: Path,
        urls: Sequence[str],
        *,
        window_years: int = 5,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Download allowlisted official SEPE CSV/XLSX files and persist untouched snapshots."""
        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []
        with self._http:
            for url in urls:
                payload = self._http.get(url)
                filename = Path(url.split("?", 1)[0]).name or "sepe_datos.csv"
                taxonomy = infer_taxonomy_from_file(filename, payload.content)
                dataset_id = Path(filename).stem.lower()
                metadata = manifest.write_snapshot(
                    source=DataSource.SEPE,
                    filename=filename,
                    raw_bytes=payload.content,
                    dataset_id=dataset_id,
                    title=f"SEPE Datos del Paro — {filename}",
                    taxonomy=taxonomy,
                    official_url=SEPE_OPEN_DATA_PORTAL,
                    api_url=payload.url,
                    retrieved_at=payload.retrieved_at,
                    http_status=payload.status_code,
                    transport="http",
                )
                indicators = _build_monthly_indicators(
                    payload.content, filename, metadata, window_years=window_years
                )
                results.append((metadata, indicators))
        return results

    def ingest_local_files(
        self,
        input_dir: Path,
        *,
        window_years: int = 5,
    ) -> list[tuple[SourceMetadata, list[MarketIndicator]]]:
        """Ingest official SEPE CSV/XLSX/XLS files already placed inside ``.input/sepe/``."""
        sepe_dir = input_dir / DataSource.SEPE.value
        if not sepe_dir.is_dir():
            return []

        manifest = ManifestManager(input_dir)
        results: list[tuple[SourceMetadata, list[MarketIndicator]]] = []
        for file_path in sorted(sepe_dir.iterdir()):
            suffix = file_path.suffix.lower()
            if (
                not file_path.is_file()
                or file_path.name.startswith(".")
                or suffix not in (".csv", ".xlsx", ".xlsm", ".xls")
            ):
                continue
            raw_bytes = file_path.read_bytes()
            taxonomy = (
                TaxonomyScope.ICT_SPECIALISTS_ISCO
                if suffix == ".xls"
                else infer_taxonomy_from_file(file_path.name, raw_bytes)
            )
            dataset_id = file_path.stem.lower()
            metadata = manifest.write_snapshot(
                source=DataSource.SEPE,
                filename=file_path.name,
                raw_bytes=raw_bytes,
                dataset_id=dataset_id,
                title=f"SEPE Datos del Paro — {file_path.name}",
                taxonomy=taxonomy,
                official_url=SEPE_OPEN_DATA_PORTAL,
                api_url=f"{SEPE_BASE_URL}/{file_path.name}",
                retrieved_at=datetime.now(UTC),
                http_status=None,
                transport="local",
                notes="Ingested from local official SEPE file in .input/sepe/.",
            )
            indicators = (
                parse_sepe_occupation_xls(raw_bytes, file_path.name, metadata)
                if suffix == ".xls"
                else _build_monthly_indicators(
                    raw_bytes, file_path.name, metadata, window_years=window_years
                )
            )
            results.append((metadata, indicators))
        return results
