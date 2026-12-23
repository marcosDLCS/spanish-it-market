# 🤖 AGENTS.md — Autonomous AI Agent Guide

Operational manual, domain reference, and architectural blueprint for autonomous AI agents collaborating on **Spanish IT Market (`sim`)**.

---

## 1. 🎯 Project Overview & Mission

`spanish-it-market` (`sim`) is a **Python CLI tool and reporting engine** that analyzes the **last 5 years of IT labour-market evolution in Spain and compares it against the European market**, backed exclusively by official public statistical sources:

- **INE (Instituto Nacional de Estadística):** Direct Tempus3 JSON API by default, plus an optional `--ine-mcp` adapter compatible with [`es-ine/mcp`](https://github.com/es-ine/mcp) (primary EPA table `65134` for CNO-11 ICT occupations `27` & `38` across all sectors; optional Section J / CNAE-09 tables `65123` / `79281`).
- **SEPE (Datos del Paro):** Official 5-year monthly statistical `.xls` workbooks (registered unemployment Sheet `1.3` and annual cumulative contracts Sheet `2.3A`) filtered to CNO-11 ICT subgroups `27` & `38` across all sectors, plus CSV/XLSX override support.
- **Eurostat:** Official Dissemination JSON-stat API (`isoc_sks_itspt` ICT specialists and NACE Rev.2 Section J / J62 series) comparing Spain (`ES`) against the EU-27 average (`EU27_2020`), a curated peer group (`DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`), and all 27 EU member states solely to compute Spain's exact EU-27 ranking.

### Core Deliverables
- **80-Column Rich Console Output:** Concise, `NO_COLOR`-safe terminal summary of key 5-year trends, Spain vs. EU-27 gaps, peer comparisons, EU-27 rank, and source citations.
- **Single-Page Self-Contained HTML Report:** Bilingual (EN/ES), WCAG 2.1 AA storytelling report exported to `.output/` with native inline SVG charts, Light / Dark / High-Contrast themes, font scaling, print styles, and zero external CDN dependencies.
- **Verifiable Data Provenance:** Untracked raw snapshots in `.input/<source>/` paired with `.input/manifest.json` (endpoint/table ID, official URL, UTC retrieval timestamp, SHA-256 digest).

---

## 2. 🧩 Architecture & Component Boundaries

The codebase follows the layered architecture of `marcosDLCS/electricity-share-distributor`:

- **CLI & Dispatch (`src/cli.py`):** Lazy-loaded Typer application exposing `fetch`, `doctor`, `report`, `config`, and `clean` (plus root `-V`/`--version` and `-h`/`--help`).
- **Application Services (`src/services/`):** Workflow orchestrators (`fetch_service.py`, `doctor_service.py`, `report_service.py`) decoupling CLI presentation from ingestion, curation, and rendering.
- **Domain Core (`src/domain/`):** Pure frozen dataclasses, taxonomy enums, citation models, and typed domain exceptions (`SimError` hierarchy in `exceptions.py`, `models.py`, `sources.py`).
- **Configuration & Localization (`src/config.py`, `src/i18n.py`):** Persistent `.sim_config.json` settings and structured EN/ES localization registry with automated key-symmetry verification.
- **Ingestion & Provenance (`src/ingestion/`):** Direct INE Tempus3 JSON client (`ine_api.py`), optional `--ine-mcp` adapter (`ine_mcp.py`), pure-Python BIFF8 `.xls` reader (`xls_reader.py`), SEPE parser & 5-year discovery (`sepe.py`), Eurostat JSON-stat client (`eurostat.py`), SHA-256 manifest manager (`manifest.py`), and pre-flight auditor (`doctor.py`).
- **Curation & Metrics (`src/curation/`):** Non-destructive transformation pipeline (`curator.py`, `metrics.py`) computing 5-year evolution, YoY `%` deltas, CAGR, EU-27 gaps, peer comparisons, and EU-27 ranking into `.curated/`.
- **Presentation (`src/presentation/`):** 80-column Rich views (`console.py`, `views/`), shared provenance citation formatter (`views/common.py`), and self-contained bilingual HTML storytelling report (`html_report.py`, `story/` with `styles.py`, `charts.py`, `renderer.py`, `scripts.py`, `i18n.py`).
- **Security & Versioning (`src/security.py`, `src/version.py`):** Repository hygiene, secret/path scanner, tracked-data-folder guard (`--staged`, `--history`), and automated CalVer (`YYYY.MM.NNN`) manager.

---

## 3. 🛠️ Technology Stack & Standards

| Component | Technology | Standard / Role |
| :--- | :--- | :--- |
| **Runtime** | Python 3.14+ | Native union syntax (`X \| Y`), frozen dataclasses, strict typing (local pyenv `3.14.8` available) |
| **CLI & UI** | Typer & Rich | Lazy command parsing, 80-column tables, `NO_COLOR`-safe output |
| **HTTP & Parsing** | HTTPX + minimal CSV/XLSX parsing | HTTPS-only official allowlist, bounded retries/timeouts, SEPE tabular ingestion |
| **Reports & Charts** | Native HTML + Inline SVG | 100% self-contained single-page report, zero external JS charting frameworks |
| **Quality & Release** | Pytest, Ruff, Pre-commit, CalVer | Deterministic offline tests, lint/format hooks, per-commit `YYYY.MM.NNN` |

---

## 4. 📐 Domain & Data-Truth Invariants

1. **Zero Fabrication or Extrapolation:** Every number, chart point, table cell, and textual conclusion in CLI or HTML output MUST trace back to an unaltered official payload recorded in `.input/manifest.json` with its exact table/dataset code, retrieval UTC timestamp, SHA-256 digest, and clickable official URL. Never invent, interpolate, or extrapolate unpublished or missing data.
2. **Strict Statistical Taxonomy Separation:** Never conflate or merge:
   - **ICT Specialists across all industries** (`ict_specialists_isco`: Eurostat ISCO-08 `isoc_sks_itspt` / INE & SEPE CNO-11 IT occupations).
   - **IT Sector employment & unemployment** (`it_sector_nace_j62`: NACE Rev.2 / CNAE-09 Section J and divisions 62–63).
3. **Dynamic 5-Year Window & Period Completeness:** Anchor the 5-year rolling window dynamically to each source's latest officially published period. Flag provisional or incomplete periods explicitly (e.g., hollow SVG markers in HTML, explicit markers in CLI) and exclude them from full-year YoY `%` deltas.
4. **European Benchmark Set:** Always compare Spain (`ES`) against:
   - The EU-27 aggregate (`EU27_2020`).
   - Curated peer countries: `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`.
   - The full set of 27 EU member states strictly for computing Spain's exact EU-27 ranking.
5. **Untracked Runtime Directories:** Keep all downloaded raw data, intermediate metrics, and generated reports outside version control in `.input/`, `.curated/`, and `.output/` (all git-ignored).
6. **Post-v1 Deferred Roadmap (Out of Scope for Initial Cycle):** Ideas such as INE ETCL/EES salary & labour-cost comparisons, job vacancies, gender gap analysis, and Spanish regional (CCAA) breakdowns are intentionally deferred until v1 core accuracy, provenance, CLI, and HTML report tasks are complete, without crowding the 2-task-per-category `BACKLOG.md` cap.

---

## 5. 🤖 Directives for Autonomous AI Agents

- **🛡️ Directive 1 — Hygiene, Security & Official Allowlist:** Never commit secrets, local filesystem paths, or files inside `.input/`, `.curated/`, or `.output/`. Restrict all ingestion requests to HTTPS-only allowlisted official INE, SEPE, and Eurostat hostnames. Once implemented, verify with:
  ```bash
  python3 -m src.security            # Scans workspace files and git history
  python3 -m src.security --staged   # Pre-commit staged diff verification
  ```
- **🌐 Directive 2 — English Codebase:** Write all code, comments, docstrings, test names, internal identifiers, and commit messages in **English**; maintain strict EN/ES parity for user-facing CLI strings, HTML reports, and bilingual guides.
- **🎯 Directive 3 — Strict Modern Typing:** Enforce strict Python 3.14+ type hints (`X | Y` union syntax, frozen dataclasses) across all modules; avoid bare `Any` (`ANN401`).
- **🚨 Directive 4 — Domain Exceptions:** Raise typed domain exceptions (`SimError` subclasses) with clear user-facing messages—never leak raw tracebacks during expected failures.
- **🖥️ Directive 5 — 80-Column Terminal Rule:** Render all Rich tables cleanly within **80 columns** (`no_wrap=True` on numeric, percentage, and dataset/country code columns) and support `NO_COLOR`/plain terminals.
- **🧪 Directive 6 — Offline Deterministic Tests:** Cover all changes with automated unit/integration tests in `tests/` using mocked/schema-faithful offline fixtures (zero live network access in Pytest).
- **🧹 Directive 7 — Ruff & Pre-Commit Adherence:** Pass `ruff check --fix .` and `ruff format .` prior to committing.
- **📝 Directive 8 — Conventional Commits & CalVer:** Use Conventional Commits (`feat:`, `fix:`, `perf:`, `refactor:`, `docs:`, `chore:`) and bump CalVer via `python3 -m src.version bump` (`check` validates sync) once `src/version.py` is in place.
- **📚 Directive 9 — Documentation & Backlog Sync:** Keep `docs/SOURCES.md`, `docs/GUIDE_EN.md`, and `docs/GUIDE_ES.md` synchronized with any dataset, filter, CLI, or report change. Track work in [`BACKLOG.md`](BACKLOG.md) under the 7 categories (`Features`, `Architecture`, `Cohesion`, `Security`, `Documentation`, `Simplicity`, `Design`; **max 2 tasks per category**) and remove completed items immediately.
