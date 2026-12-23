"""Frozen domain models with cryptographic provenance and taxonomy invariants."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from src.domain.exceptions import ValidationError
from src.domain.sources import (
    DataSource,
    PeriodFrequency,
    PeriodStatus,
    TaxonomyScope,
    validate_official_https_url,
)

SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
MANIFEST_SCHEMA_VERSION = "1.0"


def _require_utc_datetime(value: datetime, field_name: str) -> None:
    """Validate that a datetime is timezone-aware and normalized to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError(f"'{field_name}' must be a timezone-aware UTC datetime.")
    if value.utcoffset() != UTC.utcoffset(value):
        raise ValidationError(f"'{field_name}' must be in UTC (got tzinfo={value.tzinfo}).")


def _parse_utc_iso(raw: object, field_name: str) -> datetime:
    """Parse an ISO-8601 UTC timestamp string into a timezone-aware datetime."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValidationError(f"'{field_name}' must be a non-empty ISO-8601 timestamp string.")
    normalized = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValidationError(f"Invalid ISO-8601 timestamp for '{field_name}': {raw}") from exc
    if dt.tzinfo is None:
        raise ValidationError(f"'{field_name}' must include timezone information (UTC).")
    return dt.astimezone(UTC)


def _require_relative_posix_path(path_value: str) -> None:
    """Reject absolute paths and parent traversal in manifest local_path entries."""
    if not path_value or path_value.startswith("/") or path_value.startswith("\\"):
        raise ValidationError(f"'local_path' must be a relative path (got '{path_value}').")
    if ".." in path_value.replace("\\", "/").split("/"):
        raise ValidationError(f"'local_path' must not contain '..' segments: '{path_value}'.")


@dataclass(frozen=True)
class SourceMetadata:
    """Immutable provenance record for a raw official dataset snapshot."""

    source: DataSource
    dataset_id: str
    title: str
    taxonomy: TaxonomyScope
    official_url: str
    api_url: str
    retrieved_at: datetime
    sha256: str
    local_path: str
    http_status: int | None = None
    transport: str = "http"
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.dataset_id.strip():
            raise ValidationError("'dataset_id' must be a non-empty string.")
        if not self.title.strip():
            raise ValidationError("'title' must be a non-empty string.")
        _require_utc_datetime(self.retrieved_at, "retrieved_at")
        if not SHA256_PATTERN.match(self.sha256):
            raise ValidationError(
                f"'sha256' must be a 64-character lowercase hex digest (got '{self.sha256}')."
            )
        _require_relative_posix_path(self.local_path)
        if self.transport == "http":
            validate_official_https_url(self.official_url)
            validate_official_https_url(self.api_url)
        else:
            validate_official_https_url(self.official_url)

    def to_dict(self) -> dict[str, str | int | None]:
        """Serialize provenance metadata into a JSON-compatible dict."""
        return {
            "source": self.source.value,
            "dataset_id": self.dataset_id,
            "title": self.title,
            "taxonomy": self.taxonomy.value,
            "official_url": self.official_url,
            "api_url": self.api_url,
            "retrieved_at": self.retrieved_at.isoformat().replace("+00:00", "Z"),
            "sha256": self.sha256,
            "local_path": self.local_path,
            "http_status": self.http_status,
            "transport": self.transport,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, object]) -> SourceMetadata:
        """Deserialize and validate a SourceMetadata record from a mapping."""
        required = (
            "source",
            "dataset_id",
            "title",
            "taxonomy",
            "official_url",
            "api_url",
            "retrieved_at",
            "sha256",
            "local_path",
        )
        for field_name in required:
            if field_name not in raw:
                raise ValidationError(f"Manifest entry missing required field '{field_name}'.")

        http_status_raw = raw.get("http_status")
        http_status: int | None
        if http_status_raw is None:
            http_status = None
        elif isinstance(http_status_raw, int) and not isinstance(http_status_raw, bool):
            http_status = http_status_raw
        else:
            raise ValidationError(f"'http_status' must be an int or None (got {http_status_raw}).")

        try:
            source = DataSource(str(raw["source"]))
            taxonomy = TaxonomyScope(str(raw["taxonomy"]))
        except ValueError as exc:
            raise ValidationError(f"Invalid enum value in manifest entry: {exc}") from exc

        return cls(
            source=source,
            dataset_id=str(raw["dataset_id"]),
            title=str(raw["title"]),
            taxonomy=taxonomy,
            official_url=str(raw["official_url"]),
            api_url=str(raw["api_url"]),
            retrieved_at=_parse_utc_iso(raw["retrieved_at"], "retrieved_at"),
            sha256=str(raw["sha256"]),
            local_path=str(raw["local_path"]),
            http_status=http_status,
            transport=str(raw.get("transport", "http")),
            notes=str(raw.get("notes", "")),
        )


@dataclass(frozen=True)
class TimeSeriesPoint:
    """Single official statistical observation tagged with status and taxonomy."""

    period: str
    year: int
    subperiod: int | None
    frequency: PeriodFrequency
    geo: str
    value: float | None
    unit: str
    status: PeriodStatus = PeriodStatus.FINAL
    taxonomy: TaxonomyScope = TaxonomyScope.ICT_SPECIALISTS_ISCO

    @property
    def is_complete_for_yoy(self) -> bool:
        """Return True only when the observation is final and numerically present."""
        return self.status is PeriodStatus.FINAL and self.value is not None


@dataclass(frozen=True)
class MarketIndicator:
    """Coherent time-series indicator enforcing strict single-taxonomy integrity."""

    indicator_id: str
    label: str
    taxonomy: TaxonomyScope
    frequency: PeriodFrequency
    unit: str
    points: tuple[TimeSeriesPoint, ...]
    source: SourceMetadata

    def __post_init__(self) -> None:
        if self.source.taxonomy != self.taxonomy:
            raise ValidationError(
                f"Indicator '{self.indicator_id}' taxonomy '{self.taxonomy.value}' does not match "
                f"source taxonomy '{self.source.taxonomy.value}'."
            )
        for point in self.points:
            if point.taxonomy != self.taxonomy:
                raise ValidationError(
                    f"Indicator '{self.indicator_id}' taxonomy '{self.taxonomy.value}' conflicts "
                    f"with point period '{point.period}' taxonomy '{point.taxonomy.value}'."
                )


@dataclass(frozen=True)
class ProvenanceManifest:
    """Versioned manifest indexing every raw official snapshot in .input/."""

    schema_version: str
    generated_at: datetime
    entries: tuple[SourceMetadata, ...]

    def __post_init__(self) -> None:
        if not self.schema_version.strip():
            raise ValidationError("'schema_version' must be a non-empty string.")
        _require_utc_datetime(self.generated_at, "generated_at")

    def to_dict(self) -> dict[str, object]:
        """Serialize the manifest into a JSON-compatible dictionary."""
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at.isoformat().replace("+00:00", "Z"),
            "entries": [entry.to_dict() for entry in self.entries],
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, object]) -> ProvenanceManifest:
        """Deserialize and validate a ProvenanceManifest from a mapping."""
        schema_version = raw.get("schema_version")
        if not isinstance(schema_version, str) or not schema_version.strip():
            raise ValidationError("Manifest missing valid 'schema_version'.")
        generated_at = _parse_utc_iso(raw.get("generated_at"), "generated_at")
        raw_entries = raw.get("entries")
        if not isinstance(raw_entries, list):
            raise ValidationError("Manifest 'entries' must be a list.")
        entries: list[SourceMetadata] = []
        for idx, item in enumerate(raw_entries):
            if not isinstance(item, Mapping):
                raise ValidationError(f"Manifest entry at index {idx} must be an object.")
            entries.append(SourceMetadata.from_dict(item))
        return cls(
            schema_version=schema_version,
            generated_at=generated_at,
            entries=tuple(entries),
        )
