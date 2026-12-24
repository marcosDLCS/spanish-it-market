"""Shared provenance citation and status formatters for Rich CLI and HTML reports."""

from __future__ import annotations

from html import escape
from urllib.parse import urlparse

from rich import box
from rich.table import Table

from src.domain.models import ProvenanceManifest, SourceMetadata
from src.domain.sources import PeriodStatus
from src.i18n import t
from src.presentation.console import get_console, is_plain_mode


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


def render_provenance_table(manifest: ProvenanceManifest, *, lang: str = "en") -> None:
    """Render an 80-column provenance citation table referencing every snapshot."""
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    table = Table(title=t("report.prov_title", lang), box=box_style, width=80)
    table.add_column(t("report.prov_col_source", lang), style="code", no_wrap=True, width=10)
    table.add_column(t("report.prov_col_dataset", lang), no_wrap=True, width=16)
    table.add_column(t("report.prov_col_taxonomy", lang), no_wrap=True, width=20)
    table.add_column(t("report.prov_col_date", lang), no_wrap=True, width=10)
    table.add_column("SHA-256", style="muted", no_wrap=True, width=12)

    for entry in manifest.entries:
        table.add_row(
            entry.source.value.upper(),
            entry.dataset_id[:16],
            entry.taxonomy.value[:20],
            entry.retrieved_at.strftime("%Y-%m-%d"),
            entry.sha256[:12],
        )

    con = get_console()
    con.print(table)
    for entry in manifest.entries:
        con.print(f"[muted]• {format_source_badge(entry)}: {entry.official_url}[/muted]")
