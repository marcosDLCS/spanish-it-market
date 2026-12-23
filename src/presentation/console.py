"""Shared 80-column, NO_COLOR-safe Rich console configuration for sim."""

from __future__ import annotations

import os
from typing import Final

from rich.console import Console
from rich.theme import Theme

CONSOLE_WIDTH: Final[int] = 80

CUSTOM_THEME: Final[Theme] = Theme(
    {
        "primary": "bold cyan",
        "accent": "bold blue",
        "success": "bold green",
        "warning": "bold yellow",
        "danger": "bold red",
        "muted": "dim",
        "code": "cyan",
    }
)

_plain_mode: bool = False
_no_color_override: bool | None = None

console: Console = Console(
    theme=CUSTOM_THEME,
    width=CONSOLE_WIDTH,
    no_color=bool(os.environ.get("NO_COLOR")),
    highlight=False,
)


def configure_console(plain: bool | None = None, no_color: bool | None = None) -> Console:
    """Reconfigure the shared Rich console for plain or NO_COLOR terminals."""
    global console, _plain_mode, _no_color_override
    if plain is not None:
        _plain_mode = plain
    if no_color is not None:
        _no_color_override = no_color

    env_no_color = bool(os.environ.get("NO_COLOR"))
    effective_no_color = _plain_mode or env_no_color or bool(_no_color_override)
    console = Console(
        theme=CUSTOM_THEME,
        width=CONSOLE_WIDTH,
        no_color=effective_no_color,
        highlight=False,
        legacy_windows=False,
    )
    return console


def get_console() -> Console:
    """Return the active shared Rich console instance."""
    return console


def is_plain_mode() -> bool:
    """Return True when ASCII plain mode is active."""
    return _plain_mode
