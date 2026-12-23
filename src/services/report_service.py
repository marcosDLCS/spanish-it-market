"""Application service orchestrating curation, console reporting, and HTML export."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.config import clear_directory
from src.curation.curator import CuratedDataset, MarketCurator
from src.presentation.html_report import export_html_report


@dataclass(frozen=True)
class ReportResult:
    """Result produced by `ReportService.generate`."""

    curated: CuratedDataset
    html_path: Path | None


class ReportService:
    """Coordinates non-destructive curation and self-contained HTML report export."""

    def generate(
        self,
        input_dir: Path,
        curated_dir: Path,
        output_dir: Path,
        *,
        window_years: int = 5,
        lang: str = "en",
        export_html: bool = True,
    ) -> ReportResult:
        """Curate verified snapshots, clear previous reports, and optionally export HTML."""
        curated = MarketCurator(window_years=window_years).curate(input_dir, curated_dir)
        clear_directory(output_dir)
        html_path = export_html_report(curated, output_dir, lang=lang) if export_html else None
        return ReportResult(curated=curated, html_path=html_path)
