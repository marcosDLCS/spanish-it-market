"""Shared provenance citation formatters for Rich CLI and HTML reports."""

from __future__ import annotations

from rich import box
from rich.table import Table

from src.domain.models import ProvenanceManifest, SourceMetadata
from src.presentation.console import get_console, is_plain_mode


def format_source_badge(entry: SourceMetadata) -> str:
    """Format a compact canonical dataset badge (e.g. 'EUROSTAT:isoc_sks_itspt')."""
    transport = " (MCP)" if entry.transport == "ine-mcp" else ""
    return f"{entry.source.value.upper()}:{entry.dataset_id}{transport}"


def format_citation_text(entry: SourceMetadata, *, lang: str = "en") -> str:
    """Format a single-line human-readable provenance citation with date and SHA prefix."""
    utc_date = entry.retrieved_at.strftime("%Y-%m-%d")
    label = "Fuente" if lang == "es" else "Source"
    return (
        f"{label}: {format_source_badge(entry)} | "
        f"{utc_date} UTC | SHA:{entry.sha256[:10]} | {entry.official_url}"
    )


def render_provenance_table(manifest: ProvenanceManifest, *, lang: str = "en") -> None:
    """Render an 80-column provenance citation table referencing every snapshot."""
    is_es = lang == "es"
    title = "FUENTES Y TRAZABILIDAD (SHA-256)" if is_es else "SOURCES & PROVENANCE (SHA-256)"
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    table = Table(title=title, box=box_style, width=80)
    table.add_column("Fuente" if is_es else "Source", style="code", no_wrap=True, width=10)
    table.add_column("Código" if is_es else "Dataset", no_wrap=True, width=16)
    table.add_column("Taxonomía" if is_es else "Taxonomy", no_wrap=True, width=20)
    table.add_column("Fecha UTC" if is_es else "UTC Date", no_wrap=True, width=10)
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
