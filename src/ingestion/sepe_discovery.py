"""Official SEPE HTML discovery helpers and workbook reference model."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final
from urllib.parse import urljoin

from src.domain.exceptions import ValidationError
from src.domain.sources import validate_official_https_url

SPANISH_MONTHS: Final[dict[str, int]] = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_HREF_RE = re.compile(r"""href=["']([^"']+)["']""", re.IGNORECASE)
_MONTHLY_PAGE_RE = re.compile(r"/(20\d{2})/([a-zñáéíóú]+)\.html$", re.IGNORECASE)
_EMPLEO_XLS_RE = re.compile(r"estad.*empleo.*\.xls$", re.IGNORECASE)
_CONTRATOS_ACUM_XLS_RE = re.compile(r"estad.*contratos.*acum.*\.xls$", re.IGNORECASE)


@dataclass(frozen=True)
class SepeOccupationWorkbookRef:
    """Verified reference to an official SEPE monthly statistical .xls workbook."""

    kind: str  # "empleo" or "contratos"
    year: int
    month: int
    page_url: str
    xls_url: str


def normalize_header(value: str) -> str:
    """Lowercase and strip Spanish accents for tolerant header and URL matching."""
    return (
        value.strip()
        .lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ñ", "n")
    )


def extract_dataset_title(item: Mapping[str, object]) -> str:
    """Extract the display title from a datos.gob.es catalog entry."""
    title = item.get("title", "")
    if isinstance(title, list) and title:
        first = title[0]
        if isinstance(first, Mapping):
            return str(first.get("_value", ""))
    return str(title)


def extract_monthly_pages(html_text: str, index_url: str) -> dict[tuple[int, int], str]:
    """Extract (year, month) -> verified official monthly page URL pairs from SEPE HTML."""
    pages: dict[tuple[int, int], str] = {}
    for href in _HREF_RE.findall(html_text):
        cleaned = href.strip()
        match = _MONTHLY_PAGE_RE.search(cleaned.split("?", 1)[0])
        if not match:
            continue
        year = int(match.group(1))
        month_norm = normalize_header(match.group(2))
        month = SPANISH_MONTHS.get(month_norm)
        if month is None:
            continue
        full_url = urljoin(index_url, cleaned)
        try:
            validated = validate_official_https_url(full_url)
        except ValidationError:
            continue
        pages[(year, month)] = validated
    return pages


def select_target_periods(
    available_periods: Sequence[tuple[int, int]],
    *,
    window_years: int,
) -> list[tuple[int, int]]:
    """Select latest `window_years` December releases plus latest month of any newer year."""
    if not available_periods:
        return []
    dec_years = sorted({y for y, m in available_periods if m == 12})
    selected: list[tuple[int, int]] = []
    if dec_years:
        target_dec = dec_years[-max(1, window_years) :]
        selected.extend((y, 12) for y in target_dec)
        max_dec_year = target_dec[-1]
        newer = sorted(ym for ym in available_periods if ym[0] > max_dec_year)
        if newer:
            selected.append(newer[-1])
    else:
        selected.append(max(available_periods))
    return sorted(set(selected))


def extract_workbook_xls_url(html_text: str, page_url: str, kind: str) -> str | None:
    """Locate the official SEPE .xls workbook link inside a monthly statistics page."""
    pattern = _EMPLEO_XLS_RE if kind == "empleo" else _CONTRATOS_ACUM_XLS_RE
    for href in _HREF_RE.findall(html_text):
        cleaned = href.strip()
        path_only = cleaned.split("?", 1)[0]
        filename = Path(path_only).name
        if not pattern.search(filename):
            continue
        fname_lower = filename.lower()
        if kind == "empleo" and any(
            skip in fname_lower for skip in ("resumen", "provincia", "ccaa")
        ):
            continue
        full_url = urljoin(page_url, cleaned)
        try:
            return validate_official_https_url(full_url)
        except ValidationError:
            continue
    return None
