"""Application service orchestrating `sim doctor` audits."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.ingestion.doctor import DataDoctor, DoctorReport


class DoctorService:
    """Runs non-destructive integrity, checksum, schema, and staleness audits."""

    def run(
        self,
        input_dir: Path,
        *,
        stale_after_days: int = 35,
        window_years: int = 5,
        now: datetime | None = None,
    ) -> DoctorReport:
        """Audit all snapshots registered in ``input_dir / manifest.json``."""
        doctor = DataDoctor(stale_after_days=stale_after_days, window_years=window_years)
        return doctor.audit(input_dir, now=now)
