"""Global configuration, directory layout, and persistent settings for sim."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Final

from src.domain.exceptions import ConfigError
from src.domain.sources import DataSource

DEFAULT_INPUT_DIR: Final[Path] = Path(".input")
DEFAULT_CURATED_DIR: Final[Path] = Path(".curated")
DEFAULT_OUTPUT_DIR: Final[Path] = Path(".output")
CONFIG_FILE_PATH: Final[Path] = Path(".sim_config.json")

DEFAULT_WINDOW_YEARS: Final[int] = 5
MIN_WINDOW_YEARS: Final[int] = 1
MAX_WINDOW_YEARS: Final[int] = 15

SUPPORTED_LANGUAGES: Final[dict[str, str]] = {
    "en": "English",
    "english": "English",
    "es": "Español",
    "spanish": "Español",
    "español": "Español",
    "espanol": "Español",
}


@dataclass
class AppConfig:
    """Persistent user and application settings stored in .sim_config.json."""

    language: str = "en"
    window_years: int = DEFAULT_WINDOW_YEARS
    input_dir: str = ".input"
    curated_dir: str = ".curated"
    output_dir: str = ".output"
    ine_mcp_enabled: bool = False
    ine_mcp_command: str = "uvx ine-mcp"
    ine_mcp_url: str | None = None
    version: str | None = None


def normalize_language_code(lang_raw: str) -> str:
    """Normalize a language string into 'en' or 'es'.

    Raises:
        ConfigError: If the language is not supported.
    """
    clean = lang_raw.strip().lower()
    if clean in ("en", "english"):
        return "en"
    if clean in ("es", "spanish", "español", "espanol"):
        return "es"
    raise ConfigError(
        f"Unsupported language '{lang_raw}'. Supported options: 'en' (English), 'es' (Spanish)."
    )


def validate_window_years(years: int) -> int:
    """Validate that the rolling analysis window is between 1 and 15 years.

    Raises:
        ConfigError: If ``years`` is outside the allowed range.
    """
    if isinstance(years, bool) or not (MIN_WINDOW_YEARS <= years <= MAX_WINDOW_YEARS):
        raise ConfigError(
            f"Invalid window_years '{years}'. Must be an integer between "
            f"{MIN_WINDOW_YEARS} and {MAX_WINDOW_YEARS}."
        )
    return years


def load_config(path: Path | None = None) -> AppConfig:
    """Load persistent configuration from disk, returning defaults if absent."""
    target = path or CONFIG_FILE_PATH
    if not target.exists():
        return AppConfig()

    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Failed to read configuration file '{target}': {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError(f"Configuration file '{target}' must contain a JSON object.")

    language = normalize_language_code(str(raw.get("language", "en")))
    window_raw = raw.get("window_years", DEFAULT_WINDOW_YEARS)
    if not isinstance(window_raw, int) or isinstance(window_raw, bool):
        raise ConfigError(f"Invalid 'window_years' value in '{target}': {window_raw}")
    window_years = validate_window_years(window_raw)

    ine_mcp_enabled_raw = raw.get("ine_mcp_enabled", False)
    if not isinstance(ine_mcp_enabled_raw, bool):
        raise ConfigError(f"Invalid 'ine_mcp_enabled' value in '{target}': {ine_mcp_enabled_raw}")

    mcp_url_raw = raw.get("ine_mcp_url")
    ine_mcp_url = str(mcp_url_raw).strip() if isinstance(mcp_url_raw, str) and mcp_url_raw else None

    version_raw = raw.get("version")
    version = str(version_raw).strip() if isinstance(version_raw, str) and version_raw else None

    return AppConfig(
        language=language,
        window_years=window_years,
        input_dir=str(raw.get("input_dir", ".input")),
        curated_dir=str(raw.get("curated_dir", ".curated")),
        output_dir=str(raw.get("output_dir", ".output")),
        ine_mcp_enabled=ine_mcp_enabled_raw,
        ine_mcp_command=str(raw.get("ine_mcp_command", "uvx ine-mcp")),
        ine_mcp_url=ine_mcp_url,
        version=version,
    )


def save_config(config: AppConfig, path: Path | None = None) -> Path:
    """Validate and persist configuration as UTF-8 JSON."""
    target = path or CONFIG_FILE_PATH
    config.language = normalize_language_code(config.language)
    config.window_years = validate_window_years(config.window_years)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(config), indent=2, ensure_ascii=False) + "\n", "utf-8")
    return target


def ensure_directories(config: AppConfig | None = None) -> None:
    """Create untracked runtime directories (.input/<source>, .curated, .output)."""
    cfg = config or AppConfig()
    input_dir = Path(cfg.input_dir)
    for source in DataSource:
        (input_dir / source.value).mkdir(parents=True, exist_ok=True)
    Path(cfg.curated_dir).mkdir(parents=True, exist_ok=True)
    Path(cfg.output_dir).mkdir(parents=True, exist_ok=True)


def clear_directory(directory: Path) -> int:
    """Delete files and subdirectories inside ``directory`` while keeping the root folder."""
    if not directory.exists():
        return 0
    removed = 0
    for child in list(directory.iterdir()):
        if child.is_file() or child.is_symlink():
            child.unlink()
            removed += 1
        elif child.is_dir():
            for nested in child.rglob("*"):
                if nested.is_file() or nested.is_symlink():
                    removed += 1
            shutil.rmtree(child)
    return removed


def get_language(path: Path | None = None) -> str:
    """Return the active configured language code ('en' or 'es')."""
    try:
        return load_config(path).language
    except ConfigError:
        return "en"
