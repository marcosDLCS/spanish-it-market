"""Command-line interface entry point for Spanish IT Market (sim)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NoReturn

import typer
from rich import box
from rich.panel import Panel
from rich.table import Table

from src.config import (
    AppConfig,
    clear_directory,
    load_config,
    normalize_language_code,
    save_config,
    validate_window_years,
)
from src.domain.exceptions import SimError
from src.i18n import t
from src.presentation.console import configure_console, get_console, is_plain_mode
from src.version import get_version

app = typer.Typer(
    help="Spanish IT Market (sim): 5-year IT labour-market analysis vs. Europe.",
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
)


def _handle_cli_error(err: Exception | str, unexpected: bool = False) -> NoReturn:
    """Format domain or unexpected errors cleanly and exit with status 1."""
    if isinstance(err, (typer.Exit, typer.Abort)):
        raise err
    con = get_console()
    key = "cli.unexpected_error_prefix" if unexpected else "cli.error_prefix"
    prefix = t(key)
    con.print(f"\n[danger]{prefix}[/danger] {err}\n", markup=not is_plain_mode())
    raise typer.Exit(code=1)


@contextmanager
def _cli_error_boundary() -> Iterator[None]:
    """Catch domain and unexpected exceptions without leaking raw tracebacks."""
    try:
        yield
    except typer.Exit, typer.Abort:
        raise
    except SimError as err:
        _handle_cli_error(err)
    except Exception as exc:
        _handle_cli_error(exc, unexpected=True)


def _render_overview(lang: str) -> None:
    """Render an 80-column Rich overview banner and command table."""
    con = get_console()
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    con.print(
        Panel(
            f"[primary]{t('app.title', lang)}[/primary]  [muted]v{get_version()}[/muted]\n"
            f"{t('app.subtitle', lang)}\n\n"
            f"{t('app.overview_text', lang)}",
            title=t("app.overview_heading", lang),
            box=box_style,
            width=80,
        )
    )
    table = Table(
        title=t("cli.available_commands", lang),
        box=box_style,
        width=80,
        show_header=True,
    )
    table.add_column(t("cli.cmd_header", lang), style="code", no_wrap=True, width=10)
    table.add_column(t("cli.desc_header", lang))
    for cmd_name, desc_key in (
        ("fetch", "cli.cmd_fetch_desc"),
        ("doctor", "cli.cmd_doctor_desc"),
        ("report", "cli.cmd_report_desc"),
        ("config", "cli.cmd_config_desc"),
        ("clean", "cli.cmd_clean_desc"),
    ):
        table.add_row(cmd_name, t(desc_key, lang))
    con.print(table)


def _version_callback(value: bool) -> None:
    """Print CalVer application version when -V/--version is supplied."""
    if value:
        get_console().print(t("cli.version_label", version=get_version()))
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def root_callback(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "-V",
        "--version",
        help="Show application version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
    plain: bool = typer.Option(
        False,
        "--plain",
        help="Render ASCII plain output without colors or Unicode boxes.",
    ),
    no_color: bool = typer.Option(
        False,
        "--no-color",
        help="Disable ANSI color output.",
    ),
) -> None:
    """Global options and bare-command overview."""
    del version
    configure_console(plain=plain, no_color=no_color)
    if ctx.invoked_subcommand is None:
        with _cli_error_boundary():
            cfg = load_config()
            _render_overview(cfg.language)


@app.command("config")
def config_cmd(
    language: str | None = typer.Option(
        None, "--lang", "-l", help="Set default language ('en' or 'es')."
    ),
    window_years: int | None = typer.Option(
        None, "--years", "-y", help="Set rolling analysis window in years (1–15)."
    ),
    ine_mcp_enabled: bool | None = typer.Option(
        None, "--ine-mcp/--no-ine-mcp", help="Enable or disable the optional INE MCP adapter."
    ),
    ine_mcp_url: str | None = typer.Option(
        None, "--ine-mcp-url", help="Set Streamable HTTP URL for es-ine/mcp."
    ),
    ine_mcp_command: str | None = typer.Option(
        None, "--ine-mcp-cmd", help="Set local stdio command for es-ine/mcp."
    ),
) -> None:
    """Inspect or update persistent settings in .sim_config.json."""
    with _cli_error_boundary():
        cfg = load_config()
        changed = False

        if language is not None:
            cfg.language = normalize_language_code(language)
            changed = True
        if window_years is not None:
            cfg.window_years = validate_window_years(window_years)
            changed = True
        if ine_mcp_enabled is not None:
            cfg.ine_mcp_enabled = ine_mcp_enabled
            changed = True
        if ine_mcp_url is not None:
            cfg.ine_mcp_url = ine_mcp_url.strip() or None
            changed = True
        if ine_mcp_command is not None:
            cfg.ine_mcp_command = ine_mcp_command.strip() or cfg.ine_mcp_command
            changed = True

        if changed:
            cfg.version = get_version()
            save_config(cfg)
            get_console().print(f"[success]{t('cli.config_updated', cfg.language)}[/success]")

        _render_config_table(cfg)


def _render_config_table(cfg: AppConfig) -> None:
    """Display active configuration settings within 80 columns."""
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    table = Table(title=t("cli.config_title", cfg.language), box=box_style, width=80)
    table.add_column(t("cli.config_key_header", cfg.language), style="code", no_wrap=True, width=20)
    table.add_column(t("cli.config_val_header", cfg.language))
    for key, value in (
        ("language", cfg.language),
        ("window_years", str(cfg.window_years)),
        ("input_dir", cfg.input_dir),
        ("curated_dir", cfg.curated_dir),
        ("output_dir", cfg.output_dir),
        ("ine_mcp_enabled", str(cfg.ine_mcp_enabled)),
        ("ine_mcp_command", cfg.ine_mcp_command),
        ("ine_mcp_url", cfg.ine_mcp_url or "-"),
        ("version", cfg.version or get_version()),
    ):
        table.add_row(key, value)
    get_console().print(table)


@app.command("clean")
def clean_cmd(
    include_input: bool = typer.Option(
        False, "--all", help="Also delete raw downloaded snapshots inside .input/."
    ),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
) -> None:
    """Remove generated files from .output/, .curated/, and optionally .input/."""
    with _cli_error_boundary():
        cfg = load_config()
        targets = [Path(cfg.output_dir), Path(cfg.curated_dir)]
        if include_input:
            targets.append(Path(cfg.input_dir))

        count = sum(
            1 for folder in targets if folder.exists() for p in folder.rglob("*") if p.is_file()
        )
        con = get_console()
        if count == 0:
            con.print(t("cli.clean_none", cfg.language))
            return

        labels = ", ".join(str(p) for p in targets)
        if not yes and not typer.confirm(
            t("cli.clean_confirm", cfg.language, count=count, targets=labels)
        ):
            con.print(t("cli.clean_aborted", cfg.language))
            return

        removed = sum(clear_directory(folder) for folder in targets)
        con.print(f"[success]{t('cli.clean_done', cfg.language, count=removed)}[/success]")


@app.command("fetch")
def fetch_cmd() -> None:
    """Download official INE, SEPE, and Eurostat snapshots into .input/."""
    with _cli_error_boundary():
        cfg = load_config()
        get_console().print(f"[warning]{t('status.pending_fetch', cfg.language)}[/warning]")


@app.command("doctor")
def doctor_cmd() -> None:
    """Audit .input/ manifests, checksums, schemas, and period completeness."""
    with _cli_error_boundary():
        cfg = load_config()
        get_console().print(f"[warning]{t('status.pending_doctor', cfg.language)}[/warning]")


@app.command("report")
def report_cmd() -> None:
    """Render 80-column console summary and export single-page HTML report."""
    with _cli_error_boundary():
        cfg = load_config()
        get_console().print(f"[warning]{t('status.pending_report', cfg.language)}[/warning]")


def main() -> None:
    """Entry point invoked by the `sim` console script."""
    app()


if __name__ == "__main__":
    main()
