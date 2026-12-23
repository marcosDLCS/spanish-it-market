"""Domain exceptions for Spanish IT Market (sim)."""

from __future__ import annotations


class SimError(Exception):
    """Base exception for all domain errors within Spanish IT Market."""


class ConfigError(SimError):
    """Raised when persistent configuration values or paths are invalid."""


class IngestionError(SimError):
    """Raised when fetching, reading, or parsing official statistical datasets fails."""


class ValidationError(IngestionError):
    """Raised when provenance metadata, URLs, taxonomies, or schemas are invalid."""


class CurationError(SimError):
    """Raised when curating datasets or computing labour-market metrics fails."""


class PresentationError(SimError):
    """Raised when rendering console views or HTML reports fails."""
