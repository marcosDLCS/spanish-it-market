"""Read-only pre-flight integrity auditor for .input/ snapshots and manifests."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from src.domain.exceptions import IngestionError, ValidationError
from src.domain.models import MarketIndicator, SourceMetadata
from src.domain.sources import DataSource, PeriodStatus
from src.ingestion.eurostat import (
    EUROSTAT_ICT_DATASET,
    EUROSTAT_ICT_SEX_DATASET,
    EUROSTAT_LABOUR_COST_DATASET,
    _build_indicators_from_rows,
    decode_jsonstat_cube,
)
from src.ingestion.ine_api import (
    INE_ETCL_LABOUR_COST_TABLE_ID,
    parse_ine_epa_payload,
    parse_ine_etcl_payload,
)
from src.ingestion.ine_mcp import _extract_table_series_and_url
from src.ingestion.manifest import ManifestManager, compute_sha256
from src.ingestion.sepe import _build_monthly_indicators, parse_sepe_occupation_xls


class AuditSeverity(StrEnum):
    """Severity level for data integrity audit findings."""

    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class DatasetAuditResult:
    """Audit outcome for a single manifest-registered official dataset snapshot."""

    source: DataSource
    dataset_id: str
    taxonomy: str
    sha_ok: bool
    schema_ok: bool
    age_days: float
    is_stale: bool
    total_points: int
    provisional_points: int
    incomplete_points: int
    missing_values: int
    severity: AuditSeverity
    messages: tuple[str, ...]


@dataclass(frozen=True)
class DoctorReport:
    """Aggregated outcome of `sim doctor` across .input/manifest.json."""

    input_dir: Path
    manifest_valid: bool
    manifest_error: str | None
    results: tuple[DatasetAuditResult, ...]
    missing_sources: tuple[DataSource, ...]

    @property
    def has_errors(self) -> bool:
        """Return True if the manifest is invalid or any snapshot failed integrity checks."""
        return not self.manifest_valid or any(
            item.severity is AuditSeverity.ERROR for item in self.results
        )

    @property
    def has_warnings(self) -> bool:
        """Return True if any snapshot is stale, incomplete, or a source is absent."""
        return bool(self.missing_sources) or any(
            item.severity is AuditSeverity.WARNING for item in self.results
        )


def parse_snapshot_indicators(
    entry: SourceMetadata,
    raw_bytes: bytes,
    *,
    window_years: int = 5,
) -> list[MarketIndicator]:
    """Parse an unaltered official snapshot file into MarketIndicators without mutating disk."""
    if entry.source is DataSource.INE:
        if entry.transport == "ine-mcp":
            decoded_mcp: object = json.loads(raw_bytes.decode("utf-8"))
            if not isinstance(decoded_mcp, Mapping):
                raise IngestionError("INE MCP snapshot must be a JSON object.")
            series_list, _ = _extract_table_series_and_url(decoded_mcp, entry.dataset_id)
            normalized = json.dumps(series_list, ensure_ascii=False).encode("utf-8")
            return parse_ine_epa_payload(normalized, entry, window_years=window_years)
        if entry.dataset_id == INE_ETCL_LABOUR_COST_TABLE_ID:
            return parse_ine_etcl_payload(raw_bytes, entry, window_years=window_years)
        return parse_ine_epa_payload(raw_bytes, entry, window_years=window_years)

    if entry.source is DataSource.EUROSTAT:
        decoded_euro: object = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(decoded_euro, Mapping):
            raise IngestionError(f"Eurostat snapshot '{entry.dataset_id}' must be a JSON object.")
        rows = decode_jsonstat_cube(decoded_euro)
        extra_group_dim: str | None = None
        if entry.dataset_id == EUROSTAT_ICT_DATASET:
            labels = {
                "THS": "Employed ICT specialists (thousands)",
                "PC_EMP": "Employed ICT specialists (% of total employment)",
            }
        elif entry.dataset_id == EUROSTAT_ICT_SEX_DATASET:
            labels = {
                "F:PC": "Female share of ICT specialists (%)",
                "M:PC": "Male share of ICT specialists (%)",
                "F:THS": "Female employed ICT specialists (thousands)",
                "M:THS": "Male employed ICT specialists (thousands)",
            }
            extra_group_dim = "sex"
        elif entry.dataset_id == EUROSTAT_LABOUR_COST_DATASET:
            labels = {
                "D1_D4_MD5:EUR": "Total hourly labour cost — Section J (EUR/h)",
                "D11:EUR": "Hourly wages & salaries — Section J (EUR/h)",
            }
            extra_group_dim = "lcstruct"
        else:
            labels = {"THS_PER": "Employed persons in NACE Rev.2 Section J (thousands)"}
        return _build_indicators_from_rows(
            rows,
            entry,
            dataset_code=entry.dataset_id,
            unit_labels=labels,
            window_years=window_years,
            extra_group_dim=extra_group_dim,
        )

    if entry.source is DataSource.SEPE:
        filename = Path(entry.local_path).name
        if Path(filename).suffix.lower() == ".xls":
            return parse_sepe_occupation_xls(raw_bytes, filename, entry)
        return _build_monthly_indicators(
            raw_bytes,
            filename,
            entry,
            window_years=window_years,
        )

    raise ValidationError(f"Unsupported data source '{entry.source}'.")


class DataDoctor:
    """Validates SHA-256 checksums, schemas, staleness, and period completeness."""

    def __init__(self, stale_after_days: int = 35, window_years: int = 5) -> None:
        self.stale_after_days = max(1, stale_after_days)
        self.window_years = max(1, window_years)

    def audit(self, input_dir: Path, now: datetime | None = None) -> DoctorReport:
        """Perform a non-destructive audit over ``input_dir / manifest.json``."""
        current_time = (now or datetime.now(UTC)).astimezone(UTC)
        manager = ManifestManager(input_dir)
        try:
            manifest = manager.load()
        except ValidationError as exc:
            return DoctorReport(
                input_dir=input_dir,
                manifest_valid=False,
                manifest_error=str(exc),
                results=(),
                missing_sources=tuple(DataSource),
            )

        base_resolved = input_dir.resolve()
        results: list[DatasetAuditResult] = []
        present_sources: set[DataSource] = set()

        for entry in manifest.entries:
            present_sources.add(entry.source)
            messages: list[str] = []
            age_days = max(0.0, (current_time - entry.retrieved_at).total_seconds() / 86400.0)
            is_stale = age_days > self.stale_after_days
            sha_ok = False
            schema_ok = False
            total_points = 0
            provisional_points = 0
            incomplete_points = 0
            missing_values = 0

            candidate = (input_dir / entry.local_path).resolve()
            if not candidate.is_relative_to(base_resolved):
                messages.append(f"Path traversal blocked: {entry.local_path}")
            elif not candidate.is_file():
                messages.append(f"Snapshot file missing: {entry.local_path}")
            else:
                raw_bytes = candidate.read_bytes()
                actual_sha = compute_sha256(raw_bytes)
                if actual_sha != entry.sha256:
                    messages.append(
                        f"SHA-256 mismatch (expected {entry.sha256[:12]}, got {actual_sha[:12]})"
                    )
                else:
                    sha_ok = True
                    try:
                        indicators = parse_snapshot_indicators(
                            entry,
                            raw_bytes,
                            window_years=self.window_years,
                        )
                        schema_ok = True
                        for ind in indicators:
                            for pt in ind.points:
                                total_points += 1
                                if pt.status is PeriodStatus.PROVISIONAL:
                                    provisional_points += 1
                                elif pt.status is PeriodStatus.INCOMPLETE:
                                    incomplete_points += 1
                                if pt.value is None:
                                    missing_values += 1
                        if total_points == 0:
                            messages.append("Snapshot parsed cleanly but yielded 0 observations.")
                    except (
                        IngestionError,
                        ValidationError,
                        json.JSONDecodeError,
                        UnicodeDecodeError,
                    ) as exc:
                        messages.append(f"Schema parse error: {exc}")

            if is_stale:
                messages.append(
                    f"Snapshot is stale ({age_days:.1f} days old > {self.stale_after_days}d)."
                )
            if provisional_points > 0:
                messages.append(
                    f"{provisional_points} provisional observation(s) excluded from full-year YoY."
                )
            if incomplete_points > 0:
                messages.append(f"{incomplete_points} incomplete-period observation(s) flagged.")

            if not sha_ok or not schema_ok:
                severity = AuditSeverity.ERROR
            elif is_stale or provisional_points > 0 or incomplete_points > 0 or total_points == 0:
                severity = AuditSeverity.WARNING
            else:
                severity = AuditSeverity.OK

            results.append(
                DatasetAuditResult(
                    source=entry.source,
                    dataset_id=entry.dataset_id,
                    taxonomy=entry.taxonomy.value,
                    sha_ok=sha_ok,
                    schema_ok=schema_ok,
                    age_days=round(age_days, 1),
                    is_stale=is_stale,
                    total_points=total_points,
                    provisional_points=provisional_points,
                    incomplete_points=incomplete_points,
                    missing_values=missing_values,
                    severity=severity,
                    messages=tuple(messages),
                )
            )

        missing_sources = tuple(src for src in DataSource if src not in present_sources)
        return DoctorReport(
            input_dir=input_dir,
            manifest_valid=True,
            manifest_error=None,
            results=tuple(results),
            missing_sources=missing_sources,
        )
