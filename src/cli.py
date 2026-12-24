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
def fetch_cmd(
    source: list[str] | None = typer.Option(
        None,
        "--source",
        "-s",
        help="Source(s) to fetch: ine, sepe, eurostat (repeat flag or omit for all).",
    ),
    ine_mcp: bool | None = typer.Option(
        None,
        "--ine-mcp/--no-ine-mcp",
        help="Query INE via optional es-ine/mcp adapter instead of direct Tempus3 API.",
    ),
    ine_mcp_url: str | None = typer.Option(
        None,
        "--ine-mcp-url",
        help="Streamable HTTP endpoint URL for es-ine/mcp.",
    ),
    ine_mcp_cmd: str | None = typer.Option(
        None,
        "--ine-mcp-cmd",
        help="Local stdio command for es-ine/mcp.",
    ),
    ine_table: str | None = typer.Option(
        None,
        "--ine-table",
        help="INE EPA table ID to fetch (65134, 65123, or 79281).",
    ),
    sepe_url: list[str] | None = typer.Option(
        None,
        "--sepe-url",
        help="Official allowlisted HTTPS URL(s) for SEPE Datos del Paro CSV/XLSX files.",
    ),
    fresh: bool = typer.Option(
        False,
        "--fresh",
        help="Wipe all of .input/ before fetching instead of only selected sources.",
    ),
    years: int | None = typer.Option(
        None,
        "--years",
        "-y",
        help="Rolling window length in years anchored to latest published period.",
    ),
    lang: str | None = typer.Option(
        None,
        "--lang",
        "-l",
        help="Override display language ('en' or 'es').",
    ),
) -> None:
    """Download official INE, SEPE, and Eurostat snapshots into .input/."""
    from src.domain.exceptions import ValidationError
    from src.domain.sources import DataSource
    from src.ingestion.ine_api import INE_EPA_OCCUPATION_TABLE_ID
    from src.services.fetch_service import ALL_SOURCES, FetchService, validate_ine_table_id

    with _cli_error_boundary():
        cfg = load_config()
        active_lang = normalize_language_code(lang) if lang else cfg.language
        window_years = validate_window_years(years) if years is not None else cfg.window_years
        use_mcp = cfg.ine_mcp_enabled if ine_mcp is None else ine_mcp
        mcp_url = ine_mcp_url if ine_mcp_url is not None else cfg.ine_mcp_url
        mcp_cmd = ine_mcp_cmd if ine_mcp_cmd is not None else cfg.ine_mcp_command
        table_id = (
            validate_ine_table_id(ine_table)
            if ine_table is not None
            else INE_EPA_OCCUPATION_TABLE_ID
        )

        if source:
            selected: list[DataSource] = []
            for item in source:
                try:
                    selected.append(DataSource(item.strip().lower()))
                except ValueError as exc:
                    raise ValidationError(
                        f"Unknown source '{item}'. Valid options: ine, sepe, eurostat."
                    ) from exc
            target_sources: tuple[DataSource, ...] = tuple(selected)
        else:
            target_sources = ALL_SOURCES

        service = FetchService()
        summary = service.fetch(
            Path(cfg.input_dir),
            sources=target_sources,
            window_years=window_years,
            use_ine_mcp=use_mcp,
            ine_mcp_url=mcp_url,
            ine_mcp_command=mcp_cmd,
            ine_table_id=table_id,
            sepe_urls=tuple(sepe_url or ()),
            fresh=fresh,
        )
        _render_fetch_summary(summary, active_lang)


def _render_fetch_summary(summary: object, lang: str) -> None:
    """Render an 80-column Rich ingestion summary table."""
    from src.services.fetch_service import FetchSummary

    assert isinstance(summary, FetchSummary)
    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    table = Table(title=t("fetch.summary_title", lang), box=box_style, width=80)
    table.add_column(t("fetch.col_source", lang), style="code", no_wrap=True, width=9)
    table.add_column(t("fetch.col_dataset", lang), no_wrap=True, width=18)
    table.add_column(t("fetch.col_scope", lang), no_wrap=True, width=21)
    table.add_column(t("fetch.col_points", lang), justify="right", no_wrap=True, width=5)
    table.add_column(t("fetch.col_sha", lang), style="muted", no_wrap=True, width=12)
    table.add_column(t("fetch.col_status", lang), no_wrap=True, width=6)

    for item in summary.items:
        status_label = (
            t("fetch.status_ok", lang) if item.status == "OK" else t("fetch.status_skipped", lang)
        )
        table.add_row(
            item.source.value,
            item.dataset_id[:18],
            item.taxonomy[:21],
            str(item.point_count),
            item.sha256_short,
            status_label,
        )
    con = get_console()
    con.print(table)
    if summary.manifest_path and summary.manifest:
        con.print(
            f"[success]{t('fetch.manifest_written', lang, path=summary.manifest_path, count=len(summary.manifest.entries))}[/success]"
        )


@app.command("doctor")
def doctor_cmd(
    stale_days: int = typer.Option(
        35,
        "--stale-days",
        help="Flag snapshots older than this many days as stale.",
    ),
    lang: str | None = typer.Option(
        None,
        "--lang",
        "-l",
        help="Override display language ('en' or 'es').",
    ),
) -> None:
    """Audit .input/ manifests, checksums, schemas, and period completeness."""
    from src.services.doctor_service import DoctorService

    with _cli_error_boundary():
        cfg = load_config()
        active_lang = normalize_language_code(lang) if lang else cfg.language
        report = DoctorService().run(
            Path(cfg.input_dir),
            stale_after_days=stale_days,
            window_years=cfg.window_years,
        )
        _render_doctor_report(report, active_lang)
        if report.has_errors:
            raise typer.Exit(code=1)


def _render_doctor_report(report: object, lang: str) -> None:
    """Render an 80-column Rich audit table and actionable diagnostic lines."""
    from src.ingestion.doctor import AuditSeverity, DoctorReport

    assert isinstance(report, DoctorReport)
    con = get_console()
    if not report.manifest_valid:
        con.print(f"[danger]{report.manifest_error}[/danger]")
        return

    box_style = box.ASCII if is_plain_mode() else box.ROUNDED
    table = Table(title=t("doctor.summary_title", lang), box=box_style, width=80)
    table.add_column(t("doctor.col_source", lang), style="code", no_wrap=True, width=9)
    table.add_column(t("doctor.col_dataset", lang), no_wrap=True, width=18)
    table.add_column(t("doctor.col_sha", lang), no_wrap=True, width=5)
    table.add_column(t("doctor.col_schema", lang), no_wrap=True, width=7)
    table.add_column(t("doctor.col_age", lang), justify="right", no_wrap=True, width=6)
    table.add_column(t("doctor.col_flags", lang), justify="right", no_wrap=True, width=9)
    table.add_column(t("doctor.col_status", lang), no_wrap=True, width=7)

    for item in report.results:
        status_text = item.severity.value.upper()
        table.add_row(
            item.source.value,
            item.dataset_id[:18],
            "OK" if item.sha_ok else "FAIL",
            "OK" if item.schema_ok else "FAIL",
            f"{item.age_days:.0f}d",
            f"{item.provisional_points}/{item.incomplete_points}",
            status_text,
        )
    con.print(table)

    for item in report.results:
        for msg in item.messages:
            style = "danger" if item.severity is AuditSeverity.ERROR else "warning"
            con.print(f"[{style}]- {item.source.value}:{item.dataset_id}: {msg}[/{style}]")

    if report.missing_sources:
        missing_str = ", ".join(src.value for src in report.missing_sources)
        con.print(f"[warning]{t('doctor.missing_sources', lang, sources=missing_str)}[/warning]")

    if report.has_errors:
        con.print(f"[danger]{t('doctor.failed', lang)}[/danger]")
    elif not report.has_warnings:
        con.print(f"[success]{t('doctor.all_ok', lang)}[/success]")


@app.command("report")
def report_cmd(
    lang: str | None = typer.Option(
        None,
        "--lang",
        "-l",
        help="Override report language ('en' or 'es').",
    ),
    output_dir: Path | None = typer.Option(
        None,
        "--output-dir",
        "-o",
        help="Directory where the standalone HTML report is saved.",
    ),
    no_html: bool = typer.Option(
        False,
        "--no-html",
        help="Render the 80-column Rich console summary only without exporting HTML.",
    ),
    years: int | None = typer.Option(
        None,
        "--years",
        "-y",
        help="Override rolling window length in years.",
    ),
) -> None:
    """Render 80-column console summary and export single-page HTML report."""
    from src.presentation.views.report_view import render_console_report
    from src.services.report_service import ReportService

    with _cli_error_boundary():
        cfg = load_config()
        active_lang = normalize_language_code(lang) if lang else cfg.language
        window_years = validate_window_years(years) if years is not None else cfg.window_years
        target_out = output_dir if output_dir is not None else Path(cfg.output_dir)

        result = ReportService().generate(
            Path(cfg.input_dir),
            Path(cfg.curated_dir),
            target_out,
            window_years=window_years,
            lang=active_lang,
            export_html=not no_html,
        )
        render_console_report(result.curated, lang=active_lang)
        if result.html_path is not None:
            get_console().print(
                f"[success]{t('report.html_exported', active_lang, path=result.html_path)}[/success]"
            )


def main() -> None:
    """Entry point invoked by the `sim` console script."""
    app()


if __name__ == "__main__":
    main()
