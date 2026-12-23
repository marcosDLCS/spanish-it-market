"""Export helper for the self-contained single-page HTML report."""

from __future__ import annotations

from pathlib import Path

from src.curation.curator import CuratedDataset
from src.presentation.story.renderer import generate_html_report

DEFAULT_REPORT_FILENAME = "sim_it_market_report.html"


def export_html_report(
    curated: CuratedDataset,
    output_dir: Path,
    *,
    lang: str = "en",
    filename: str = DEFAULT_REPORT_FILENAME,
) -> Path:
    """Generate and persist the standalone bilingual HTML report inside ``output_dir``."""
    output_dir.mkdir(parents=True, exist_ok=True)
    html_text = generate_html_report(curated, lang=lang)
    target = output_dir / filename
    target.write_text(html_text, encoding="utf-8")
    return target
