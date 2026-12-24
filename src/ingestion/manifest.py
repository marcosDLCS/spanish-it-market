"""Immutable raw snapshot storage and SHA-256 provenance manifest manager."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from pathlib import Path

from src.domain.exceptions import ValidationError
from src.domain.models import MANIFEST_SCHEMA_VERSION, ProvenanceManifest, SourceMetadata
from src.domain.sources import DataSource, TaxonomyScope


def compute_sha256(data: bytes) -> str:
    """Return the lowercase hexadecimal SHA-256 digest of raw payload bytes."""
    return hashlib.sha256(data).hexdigest()


class ManifestManager:
    """Persists unaltered official snapshots in .input/<source>/ and verifies SHA-256 digests."""

    def __init__(self, input_dir: Path) -> None:
        self.input_dir = input_dir
        self.manifest_path = input_dir / "manifest.json"

    def write_snapshot(
        self,
        source: DataSource,
        filename: str,
        raw_bytes: bytes,
        *,
        dataset_id: str,
        title: str,
        taxonomy: TaxonomyScope,
        official_url: str,
        api_url: str,
        retrieved_at: datetime,
        http_status: int | None = None,
        transport: str = "http",
        notes: str = "",
    ) -> SourceMetadata:
        """Persist raw bytes untouched inside ``.input/<source>/<filename>`` and return metadata."""
        if not filename or "/" in filename or "\\" in filename or ".." in filename:
            raise ValidationError(f"Invalid snapshot filename '{filename}'.")

        source_dir = self.input_dir / source.value
        source_dir.mkdir(parents=True, exist_ok=True)
        target = source_dir / filename
        target.write_bytes(raw_bytes)

        return SourceMetadata(
            source=source,
            dataset_id=dataset_id,
            title=title,
            taxonomy=taxonomy,
            official_url=official_url,
            api_url=api_url,
            retrieved_at=retrieved_at.astimezone(UTC),
            sha256=compute_sha256(raw_bytes),
            local_path=f"{source.value}/{filename}",
            http_status=http_status,
            transport=transport,
            notes=notes,
        )

    def load(self) -> ProvenanceManifest:
        """Load and validate ``.input/manifest.json``."""
        if not self.manifest_path.is_file():
            raise ValidationError(f"Provenance manifest not found at '{self.manifest_path}'.")
        try:
            raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValidationError(
                f"Failed to parse manifest '{self.manifest_path}': {exc}"
            ) from exc
        if not isinstance(raw, dict):
            raise ValidationError("Provenance manifest root must be a JSON object.")
        return ProvenanceManifest.from_dict(raw)

    def save_entries(
        self,
        entries: Sequence[SourceMetadata],
        *,
        replace_sources: Collection[DataSource] | None = None,
    ) -> ProvenanceManifest:
        """Merge new entries by (source, dataset_id) and atomically write manifest.json.

        When ``replace_sources`` is provided, existing entries belonging to those
        sources are replaced while unaffected sources whose snapshot files still exist
        on disk are preserved.
        """
        existing: dict[tuple[DataSource, str], SourceMetadata] = {}
        if self.manifest_path.is_file():
            try:
                prior = self.load()
            except ValidationError:
                prior = None
            if prior is not None:
                replaced = set(replace_sources) if replace_sources is not None else set()
                base_resolved = self.input_dir.resolve()
                for item in prior.entries:
                    if item.source in replaced:
                        continue
                    if replace_sources is not None:
                        candidate = (self.input_dir / item.local_path).resolve()
                        if not candidate.is_relative_to(base_resolved) or not candidate.is_file():
                            continue
                    existing[(item.source, item.dataset_id)] = item

        for entry in entries:
            existing[(entry.source, entry.dataset_id)] = entry

        merged = tuple(sorted(existing.values(), key=lambda e: (e.source.value, e.dataset_id)))
        manifest = ProvenanceManifest(
            schema_version=MANIFEST_SCHEMA_VERSION,
            generated_at=datetime.now(UTC),
            entries=merged,
        )

        self.input_dir.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(manifest.to_dict(), indent=2, ensure_ascii=False) + "\n"
        fd, tmp_name = tempfile.mkstemp(prefix=".manifest_", suffix=".tmp", dir=self.input_dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, self.manifest_path)
        except OSError as exc:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise ValidationError(
                f"Failed to write manifest '{self.manifest_path}': {exc}"
            ) from exc
        return manifest

    def verify(self) -> list[str]:
        """Verify every snapshot exists inside input_dir and matches its recorded SHA-256."""
        manifest = self.load()
        errors: list[str] = []
        base_resolved = self.input_dir.resolve()
        for entry in manifest.entries:
            candidate = (self.input_dir / entry.local_path).resolve()
            if not candidate.is_relative_to(base_resolved):
                errors.append(
                    f"Path traversal detected for {entry.source.value}:{entry.dataset_id}: "
                    f"{entry.local_path}"
                )
                continue
            if not candidate.is_file():
                errors.append(
                    f"Missing snapshot for {entry.source.value}:{entry.dataset_id}: "
                    f"{entry.local_path}"
                )
                continue
            actual_sha = compute_sha256(candidate.read_bytes())
            if actual_sha != entry.sha256:
                errors.append(
                    f"SHA-256 mismatch for {entry.source.value}:{entry.dataset_id}: "
                    f"expected {entry.sha256}, got {actual_sha}"
                )
        return errors
