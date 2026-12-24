"""80-column Rich CLI views and shared provenance citation helpers."""

from src.presentation.views.common import (
    format_citation_text,
    format_number,
    format_official_link_html,
    format_period_status_marker,
    format_provenance_html,
    format_signed,
    format_source_badge,
    render_provenance_table,
)
from src.presentation.views.report_view import render_console_report

__all__ = [
    "format_citation_text",
    "format_number",
    "format_official_link_html",
    "format_period_status_marker",
    "format_provenance_html",
    "format_signed",
    "format_source_badge",
    "render_console_report",
    "render_provenance_table",
]
