# 📋 Project Improvement & Development Backlog

This document tracks prioritized, actionable development and improvement tasks for **Spanish IT Market (`sim`)**, formatted for autonomous AI agents to execute cleanly.

> [!IMPORTANT]
> **Strategic Goal & Engineering Invariants:** Build and evolve `sim` around seven strictly ordered strategic pillars used to create and prioritize tasks: **(1) Data Truth & Provenance** (every figure, table, chart, and conclusion MUST trace back to unaltered official INE, SEPE, or Eurostat datasets with exact table/dataset code, retrieval UTC timestamp, SHA-256 manifest, and clickable official source URL; never fabricate, interpolate, or extrapolate unpublished or missing data; never conflate ICT Specialists across all industries under ISCO-08 / CNO-11 with IT Sector employment/unemployment under NACE Rev.2 / CNAE-09 Section J / 62–63; explicitly mark provisional or incomplete periods and exclude them from full-year YoY `%` deltas), **(2) Simplicity** (concise, clean Python 3.14+ codebase, lean dependencies with single-source `pyproject.toml`, zero external JS charting frameworks—native inline SVG charts only), **(3) Performance** (fast cached execution and deterministic offline test runs), **(4) Didactical Documentation** (transparent data-source & methodology documentation in `docs/SOURCES.md` plus plain-language bilingual guides in `docs/GUIDE_EN.md` and `docs/GUIDE_ES.md`), **(5) Awesome / Differential Design** (editorial single-page bilingual HTML storytelling report and crisp 80-column Rich CLI craft), **(6) Accessibility** (WCAG 2.1 AA HTML report with Light / Dark / High-Contrast themes, font scale controls, keyboard/ARIA semantics, print styles, and `NO_COLOR`/plain terminal UX), and **(7) New Disruptive Features** (strictly lowest priority, deferred until core v1 accuracy, provenance, and presentation pillars are resolved—e.g., post-v1 salaries/ETCL, vacancies, gender gap, and regional CCAA breakdowns). Throughout this cycle, all core invariants remain non-negotiable: dynamic 5-year rolling window anchored to each source's latest officially published period, direct INE Tempus3 JSON API by default plus optional `--ine-mcp` adapter (`es-ine/mcp`), SEPE Datos del Paro (CNO-11 IT occupations & CNAE 62–63), Eurostat Dissemination API (Spain vs. `EU27_2020` average + curated peers `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT` + exact EU-27 ranking), untracked `.input/`, `.curated/`, and `.output/` directories, strict Python 3.14+ typing (`X | Y`, frozen dataclasses, no bare `Any`), bilingual EN/ES parity, 80-column Rich UI, CalVer (`YYYY.MM.NNN`), Ruff, Pytest, and `src/security.py` hygiene checks.

## 📐 Backlog Rules & Conventions

1. **Agent-Ready Descriptions:** Every task must have a brief, concise, and self-contained specification detailing the goal, target components, and acceptance criteria so an independent agent can pick it up immediately.
2. **Categories:** Tasks are organized into seven single-word categories:
   - **`Features`** — Functional capabilities and user-facing enhancements.
   - **`Architecture`** — Structural improvements, domain accuracy, data ingestion reliability, performance, and test coverage.
   - **`Cohesion`** — Codebase unification, pattern alignment, and shared abstractions.
   - **`Security`** — Repository hygiene, secret/path scanning, host allowlisting, vulnerability hardening, and keeping dependencies updated.
   - **`Documentation`** — Data provenance reference (`docs/SOURCES.md`), guides (`README.md`, `CONTRIBUTING.md`, `docs/GUIDE_EN.md`, `docs/GUIDE_ES.md`), CLI help strings, and developer docs.
   - **`Simplicity`** — Dead code removal, complexity reduction, deterministic fixtures, and waste elimination.
   - **`Design`** — UX/UI ergonomics, visual polish, and accessibility across console outputs, HTML reports, and documentation, adhering to best practices with modern, fresh, and cohesive aesthetics.
3. **Capacity Limit:** Maximum **2 tasks per category** at any time (fewer or zero is acceptable; never exceed 2).
4. **Prioritization:** Tasks are explicitly prioritized (`P1` High, `P2` Medium, `P3` Low) both in the summary table and within their category.
5. **Core Priority Rule:** Data truth/provenance, security/hygiene, simplicity, performance, documentation, design, and accessibility take strict precedence over speculative features.
6. **Zero Completed History:** When a task is completed, it must be **removed** from both the summary table and its category section in `BACKLOG.md`.

---

## 📊 Prioritized Task Overview

| ID | Priority | Category | Strategic Pillar | Task |
| :--- | :--- | :--- | :--- | :--- |
| `ARCH-1` | `P1` | `Architecture` | Simplicity / Architecture | Project Scaffold, Python 3.14+ Tooling & Provenance Domain Core |
| `ARCH-2` | `P1` | `Architecture` | Data Truth & Provenance | Official Data Ingestion Clients & Immutable Provenance Manifest (INE, SEPE, Eurostat) |
| `SEC-1` | `P1` | `Security` | Data Truth & Provenance / Security | Repository Hygiene, Secret Scanner & Official HTTPS Allowlist (`src/security.py`) |
| `FEAT-1` | `P1` | `Features` | Data Truth & Provenance | Data Integrity Auditor (`sim doctor`) & Curation Engine |
| `FEAT-2` | `P1` | `Features` | Awesome / Differential Design | 80-Column Rich Console Summary & Self-Contained Single-Page HTML Report (`sim report`) |
| `DOC-1` | `P1` | `Documentation` | Didactical Documentation | Data Sources, Methodology & Attribution Reference (`docs/SOURCES.md`, `README.md`, `CONTRIBUTING.md`) |
| `DOC-2` | `P2` | `Documentation` | Didactical Documentation | Bilingual User Guides (`docs/GUIDE_EN.md` & `docs/GUIDE_ES.md`) |
| `DES-1` | `P2` | `Design` | Accessibility / Awesome Design | Editorial HTML Storytelling Theme System & WCAG 2.1 AA Verification |
| `COH-1` | `P2` | `Cohesion` | Cohesion | Unified Bilingual i18n Registry & Shared Provenance Citation Formatter |
| `SIMP-1` | `P2` | `Simplicity` | Simplicity / Performance | Deterministic Offline Schema Fixtures & Zero-Bloat Dependency Audit |

---

## 🚀 Features

### `FEAT-1` (`P1`) — Data Integrity Auditor (`sim doctor`) & Curation Engine
- **Goal:** Verify downloaded raw snapshots and compute auditable 5-year IT labour-market metrics without ever distorting source figures or mixing incompatible statistical taxonomies.
- **Target Components:** `src/ingestion/doctor.py`, `src/curation/curator.py`, `src/curation/metrics.py`, `src/services/doctor_service.py`, and `tests/`.
- **Acceptance Criteria:**
  1. `sim doctor` validates `.input/manifest.json` SHA-256 digests, schema integrity, snapshot staleness, and provisional/incomplete periods, surfacing actionable diagnostics in 80-column Rich output.
  2. Curation outputs in `.curated/` compute 5-year evolution anchored to each source's latest published period, YoY `%` deltas (strictly excluding incomplete/provisional periods), CAGR, Spain vs. `EU27_2020` gap, curated peer comparisons (`DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`), and Spain's exact EU-27 ranking.
  3. ICT Specialists across all industries (`ict_specialists_isco` / CNO-11) and IT Sector metrics (`it_sector_nace_j62` / Section J & CNAE 62–63) remain strictly separated in both data models and derived series.

### `FEAT-2` (`P1`) — 80-Column Rich Console Summary & Self-Contained Single-Page HTML Report (`sim report`)
- **Goal:** Deliver both a crisp terminal briefing and a publication-grade, single-page interactive HTML report where every metric and conclusion is visibly backed by its official source.
- **Target Components:** `src/presentation/console.py`, `src/presentation/views/`, `src/presentation/html_report.py`, `src/presentation/story/`, `src/services/report_service.py`, and `tests/`.
- **Acceptance Criteria:**
  1. Renders `NO_COLOR`-safe, 80-column Rich console tables (`no_wrap=True` on numeric/percentage/code columns) summarizing 5-year Spanish IT evolution, registered unemployment/hiring trends, and European benchmarks.
  2. Exports a 100% self-contained bilingual (EN/ES) single-page HTML report to `.output/` using native inline SVG charts (hollow markers denoting provisional/incomplete periods).
  3. Every chart, table, and key takeaway displays its exact dataset/table code, retrieval period, and clickable official source URL from `.input/manifest.json`.

---

## 🏗️ Architecture

### `ARCH-1` (`P1`) — Project Scaffold, Python 3.14+ Tooling & Provenance Domain Core
- **Goal:** Establish the repository package skeleton, quality tooling, configuration persistence, lazy Typer CLI, and provenance-tagged domain models mirroring `electricity-share-distributor`.
- **Target Components:** `pyproject.toml`, `.pre-commit-config.yaml`, `src/version.py`, `src/config.py`, `src/cli.py`, `src/domain/models.py`, `src/domain/exceptions.py`, `src/domain/sources.py`, and `tests/`.
- **Acceptance Criteria:**
  1. `pyproject.toml` targets Python `>=3.14`, exposes `sim = "src.cli:main"`, configures Ruff (including `ANN401` forbidding bare `Any`), and configures Pytest.
  2. `src/version.py` implements CalVer (`YYYY.MM.NNN`) with `bump` and `check`; `src/config.py` persists `.sim_config.json`; `src/cli.py` lazily dispatches `fetch`, `doctor`, `report`, `config`, `clean`, and `-V`/`--version`.
  3. `src/domain/` defines typed exceptions (`SimError`, etc.) and frozen dataclasses tagging every observation with classification taxonomy (`ict_specialists_isco` vs. `it_sector_nace_j62`), provisional/incomplete flags, and official citation URLs.

### `ARCH-2` (`P1`) — Official Data Ingestion Clients & Immutable Provenance Manifest (INE, SEPE, Eurostat)
- **Goal:** Fetch unaltered official data from INE, SEPE, and Eurostat into untracked `.input/` directories with full cryptographic and citation provenance.
- **Target Components:** `src/ingestion/ine_api.py`, `src/ingestion/ine_mcp.py`, `src/ingestion/sepe.py`, `src/ingestion/eurostat.py`, `src/ingestion/manifest.py`, `src/services/fetch_service.py`, and `tests/`.
- **Acceptance Criteria:**
  1. `ine_api.py` queries the direct INE Tempus3 JSON API by default; `ine_mcp.py` provides an optional `--ine-mcp` adapter compatible with `es-ine/mcp`.
  2. `sepe.py` ingests SEPE Datos del Paro datasets filtered to IT CNO-11 occupations and CNAE-09 62–63; `eurostat.py` queries Eurostat JSON-stat (`isoc_sks_itspt` and NACE Rev.2 J/J62) for `ES`, `EU27_2020`, the 8 peer countries (`DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`), and all 27 EU member states for exact EU-27 ranking.
  3. Raw payloads are persisted untouched in `.input/<source>/` and recorded in `.input/manifest.json` with endpoint/table ID, official URL, UTC retrieval timestamp, and SHA-256 checksum; all tests run deterministically offline via mocks.

---

## 🔗 Cohesion

### `COH-1` (`P2`) — Unified Bilingual i18n Registry & Shared Provenance Citation Formatter
- **Goal:** Eliminate duplication between CLI and HTML copy and enforce strict EN/ES localization parity plus consistent source citations everywhere.
- **Target Components:** `src/i18n.py`, `src/presentation/story/i18n.py`, `src/presentation/views/common.py`, and `tests/test_i18n.py`.
- **Acceptance Criteria:**
  1. Automated test enforces 100% EN/ES key symmetry across CLI and HTML storytelling registries.
  2. A single shared provenance citation formatter renders dataset codes, period status markers, retrieval dates, and official URLs uniformly across Rich terminal views and HTML report sections.

---

## 🛡️ Security

### `SEC-1` (`P1`) — Repository Hygiene, Secret Scanner & Official HTTPS Allowlist (`src/security.py`)
- **Goal:** Prevent accidental leakage of local paths, secrets, or downloaded raw datasets and guarantee ingestion only contacts verified official government/EU HTTPS hosts.
- **Target Components:** `src/security.py`, `.pre-commit-config.yaml`, `src/ingestion/`, and `tests/test_security.py`.
- **Acceptance Criteria:**
  1. `src/security.py` supports `--staged` and `--history` scans flagging leaked secrets, hardcoded local filesystem paths, and any tracked files under `.input/`, `.curated/`, or `.output/`.
  2. Pre-commit hook wires `src.security --staged` alongside Ruff checks.
  3. Ingestion clients enforce an HTTPS-only allowlist of official INE, SEPE, and Eurostat hostnames with explicit timeouts and bounded retries, covered by unit tests.

---

## 📚 Documentation

### `DOC-1` (`P1`) — Data Sources, Methodology & Attribution Reference (`docs/SOURCES.md`, `README.md`, `CONTRIBUTING.md`)
- **Goal:** Document exactly where every single figure originates so any reader can independently reproduce and audit every table, chart, and conclusion.
- **Target Components:** `docs/SOURCES.md`, `README.md`, and `CONTRIBUTING.md`.
- **Acceptance Criteria:**
  1. `docs/SOURCES.md` catalogs every INE table/series ID (and its `es-ine/mcp` mapping), SEPE Datos del Paro file & CNO-11/CNAE-09 filters, Eurostat dataset code, direct official URL, unit, publication cadence, and statistical caveats (including ICT Specialists vs. IT Sector scope differences).
  2. `README.md` provides a clear quick-start workflow (`fetch`, `doctor`, `report`), untracked directory layout, and data-source links; `CONTRIBUTING.md` documents Ruff, Pytest, CalVer, Conventional Commits, `src.security`, and `BACKLOG.md` rules.

### `DOC-2` (`P2`) — Bilingual User Guides (`docs/GUIDE_EN.md` & `docs/GUIDE_ES.md`)
- **Goal:** Deliver plain-language, didactical bilingual guides covering setup, CLI workflows, and faithful interpretation of Spanish and European IT market metrics.
- **Target Components:** `docs/GUIDE_EN.md` and `docs/GUIDE_ES.md`.
- **Acceptance Criteria:**
  1. Full EN/ES structural parity explaining `sim` commands, default direct INE API vs. optional `--ine-mcp` mode, caching in `.input/`/`.curated/`/`.output/`, and how to interpret ICT Specialists vs. IT Sector series.
  2. Step-by-step instructions showing how to trace any metric in the CLI or HTML report back to its official INE, SEPE, or Eurostat portal and verify its SHA-256 entry in `.input/manifest.json`.

---

## 🧹 Simplicity

### `SIMP-1` (`P2`) — Deterministic Offline Schema Fixtures & Zero-Bloat Dependency Audit
- **Goal:** Keep the test suite blazingly fast and fully offline while preventing dependency creep and frontend asset bloat.
- **Target Components:** `tests/conftest.py`, `tests/fixtures/`, and `pyproject.toml`.
- **Acceptance Criteria:**
  1. Minimal, schema-faithful fixtures for INE, SEPE, and Eurostat power deterministic end-to-end tests (`fetch` → `doctor` → `report`) completing in under 3 seconds with zero network access.
  2. `pyproject.toml` remains the single source of lean dependencies with zero external JS/CSS charting frameworks or redundant requirement files.

---

## 🎨 Design

### `DES-1` (`P2`) — Editorial HTML Storytelling Theme System & WCAG 2.1 AA Verification
- **Goal:** Craft an accessible, self-contained, editorial-quality single-page HTML report modeled on `electricity-share-distributor`'s visual standards.
- **Target Components:** `src/presentation/story/styles.py`, `src/presentation/story/charts.py`, `src/presentation/story/renderer.py`, `src/presentation/story/scripts.py`, and `tests/test_html_report.py`.
- **Acceptance Criteria:**
  1. Includes a bespoke inline SVG favicon, Light / Dark / High-Contrast theme switcher, font-scale switcher (`sm`/`md`/`lg`/`xl`), `@media print` pagination styles, ARIA landmarks, `<title>`/`<desc>` labels on every SVG chart, and `prefers-reduced-motion` support.
  2. Automated HTML tests verify zero external CDN scripts, stylesheets, or font URLs so the report renders cleanly offline forever.
