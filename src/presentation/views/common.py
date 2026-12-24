"""Shared provenance citation and status formatters for Rich CLI and HTML reports."""

from __future__ import annotations

from html import escape
from urllib.parse import urlparse

from src.domain.models import SourceMetadata
from src.domain.sources import PeriodStatus
from src.i18n import t


def format_number(val: float | None, decimals: int = 1, suffix: str = "") -> str:
    """Format a numeric figure with thousands separators, or em-dash when missing."""
    if val is None:
        return "—"
    return f"{val:,.{decimals}f}{suffix}"


def format_signed(val: float | None, decimals: int = 2, suffix: str = "") -> str:
    """Format a signed delta with explicit leading '+' for positive values."""
    if val is None:
        return "—"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{decimals}f}{suffix}"


def format_source_badge(entry: SourceMetadata) -> str:
    """Format a compact canonical dataset badge (e.g. 'EUROSTAT:isoc_sks_itspt')."""
    transport = " (MCP)" if entry.transport == "ine-mcp" else ""
    return f"{entry.source.value.upper()}:{entry.dataset_id}{transport}"


def format_period_status_marker(
    status: PeriodStatus | None,
    *,
    lang: str = "en",
) -> tuple[str, str]:
    """Return ``(marker, localized_label)`` consistently across CLI and HTML outputs."""
    if status is None:
        return ("", t("report.status_missing", lang))
    if status is PeriodStatus.PROVISIONAL:
        return ("*", t("report.status_provisional", lang))
    if status is PeriodStatus.INCOMPLETE:
        return ("*", t("report.status_incomplete", lang))
    return ("", t("report.status_final", lang))


def format_citation_text(entry: SourceMetadata, *, lang: str = "en") -> str:
    """Format a single-line human-readable provenance citation with date and SHA prefix."""
    utc_date = entry.retrieved_at.strftime("%Y-%m-%d")
    label = t("report.prov_label", lang)
    return (
        f"{label}: {format_source_badge(entry)} | "
        f"{utc_date} UTC | SHA:{entry.sha256[:10]} | {entry.official_url}"
    )


def format_official_link_html(entry: SourceMetadata, *, lang: str = "en") -> str:
    """Format a compact, non-overflowing external link showing the official hostname."""
    url = escape(entry.official_url, quote=True)
    host = escape(urlparse(entry.official_url).hostname or entry.source.value)
    badge = format_source_badge(entry)
    aria = escape(
        f"Abrir fuente oficial {badge} en una pestaña nueva"
        if lang == "es"
        else f"Open official source {badge} in a new tab",
        quote=True,
    )
    return (
        f'<a class="ext-link" href="{url}" title="{url}" '
        f'target="_blank" rel="noopener noreferrer" aria-label="{aria}">'
        f'{host} <span aria-hidden="true">↗</span></a>'
    )


def format_provenance_html(entry: SourceMetadata | None, *, lang: str = "en") -> str:
    """Format a uniform HTML provenance citation line sharing `format_source_badge`."""
    if entry is None:
        return ""
    utc_date = entry.retrieved_at.strftime("%Y-%m-%d %H:%M UTC")
    label = escape(t("report.prov_label", lang))
    badge = escape(format_source_badge(entry))
    link_html = format_official_link_html(entry, lang=lang)
    return (
        f'<p class="source-line">'
        f"{label}: "
        f'<span class="mono">{badge}</span> · {escape(utc_date)} · '
        f'SHA-256 <span class="mono">{escape(entry.sha256[:12])}</span> · '
        f"{link_html}"
        f"</p>"
    )
