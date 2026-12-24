# 📋 Project Improvement & Development Backlog

This document tracks prioritized, actionable development and improvement tasks for **Spanish IT Market (`sim`)**, formatted for autonomous AI agents to execute cleanly.

> [!IMPORTANT]
> **Strategic Goal & Engineering Invariants:** Build and evolve `sim` around seven strictly ordered strategic pillars used to create and prioritize tasks: **(1) Data Truth & Provenance** (every figure, table, chart, and conclusion MUST trace back to unaltered official INE, SEPE, or Eurostat datasets with exact table/dataset code, retrieval UTC timestamp, SHA-256 manifest, and clickable official source URL; never fabricate, interpolate, or extrapolate unpublished or missing data; never conflate ICT Specialists across all industries under ISCO-08 / CNO-11 with IT Sector employment/unemployment under NACE Rev.2 / CNAE-09 Section J / 62–63; explicitly mark provisional or incomplete periods and exclude them from full-year YoY `%` deltas), **(2) Simplicity** (concise, clean Python 3.14+ codebase, lean dependencies with single-source `pyproject.toml`, zero external JS charting frameworks—native inline SVG charts only), **(3) Performance** (fast cached execution and deterministic offline test runs), **(4) Didactical Documentation** (transparent data-source & methodology documentation in `docs/SOURCES.md` plus plain-language bilingual guides in `docs/GUIDE_EN.md` and `docs/GUIDE_ES.md`), **(5) Awesome / Differential Design** (editorial single-page bilingual HTML storytelling report and crisp 80-column Rich CLI craft), **(6) Accessibility** (WCAG 2.1 AA HTML report with Light / Dark / High-Contrast themes, font scale controls, keyboard/ARIA semantics, print styles, and `NO_COLOR`/plain terminal UX), and **(7) New Disruptive Features** (with v1 core complete, v1.1 schedules scoped post-v1 features—ICT gender gap and IT-sector salaries/labour costs—strictly below `P1` data-truth, performance, and security work, while job vacancies and regional CCAA breakdowns remain deferred). Throughout this cycle, all core invariants remain non-negotiable: dynamic 5-year rolling window anchored to each source's latest officially published period, direct INE Tempus3 JSON API by default plus optional `--ine-mcp` adapter (`es-ine/mcp`), SEPE Datos del Paro (CNO-11 IT occupations & CNAE 62–63), Eurostat Dissemination API (Spain vs. `EU27_2020` average + curated peers `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT` + exact EU-27 ranking), untracked `.input/`, `.curated/`, and `.output/` directories, strict Python 3.14+ typing (`X | Y`, frozen dataclasses, no bare `Any`), bilingual EN/ES parity, 80-column Rich UI, CalVer (`YYYY.MM.NNN`), Ruff, Pytest, and `src/security.py` hygiene checks.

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
| `ARCH-1` | `P1` | `Architecture` | Data Truth & Provenance | Preserve Unaffected Snapshots & Local SEPE Files on Selective `sim fetch` |
| `ARCH-2` | `P1` | `Architecture` | Performance | Reuse HTTP Connections & Bounded Parallel Fetching in Ingestion |
| `SEC-1` | `P1` | `Security` | Security & Hygiene | Harden `IneMcpClient` Allowlisting, HTML/SVG Escaping Guard & Local Dependency Audit |
| `COH-1` | `P2` | `Cohesion` | Simplicity / Cohesion | Deduplicate Number Formatters & Tighten Chart/Renderer Type Contracts |
| `SIMP-1` | `P2` | `Simplicity` | Simplicity | Split Monolithic `sepe.py` & `renderer.py` Modules and Remove Dead Code |
| `DES-1` | `P2` | `Design` | Accessibility / Design | Persist HTML Report Preferences, Auto-Theme & Keyboard-Accessible Chart Tooltips |
| `DOC-1` | `P2` | `Documentation` | Didactical Documentation | Sync Bilingual Guides & `SOURCES.md` with Current CLI/SEPE Behavior + Troubleshooting |
| `FEAT-1` | `P2` | `Features` | New Disruptive Features | ICT Specialists Gender Gap Analysis (`ict_specialists_isco`: INE `65134` & Eurostat `isoc_sks_itsps`) |
| `FEAT-2` | `P3` | `Features` | New Disruptive Features | Spain vs. EU IT Sector Salaries & Labour Costs (`it_sector_nace_j62`: INE ETCL/EES & Eurostat `lc_lci_lev`) |

---

## 🚀 Features

### `FEAT-1` (`P2`) — ICT Specialists Gender Gap Analysis (`ict_specialists_isco`: INE `65134` & Eurostat `isoc_sks_itsps`)
- **Goal:** Add an official 5-year gender-gap dimension for ICT Specialists across all sectors, comparing Spain against EU-27 and peer benchmarks without mixing taxonomies.
- **Target Components:** `src/domain/sources.py`, `src/ingestion/ine_api.py`, `src/ingestion/eurostat.py`, `src/curation/curator.py`, `src/curation/metrics.py`, `src/presentation/views/report_view.py`, `src/presentation/story/`, `docs/SOURCES.md`, `docs/GUIDE_EN.md`, `docs/GUIDE_ES.md`, and `tests/`.
- **Acceptance Criteria:**
  1. Ingest official Eurostat `isoc_sks_itsps` (ICT specialists by sex, Spain + `EU27_2020` + curated peers + 27 EU states) and extract existing `Hombres`/`Mujeres` series from INE EPA table `65134` (CNO-11 `27` & `38`), strictly tagged `ict_specialists_isco` with SHA-256 manifest provenance.
  2. Curate female share `%`, 5-year evolution, Spain vs. EU-27 gap, and EU-27 rank while preserving provisional/missing values without interpolation.
  3. Render concise 80-column Rich CLI metrics and a dedicated bilingual HTML storytelling section + inline SVG chart, covered by offline schema-faithful fixtures, full EN/ES i18n parity, and updated docs.

### `FEAT-2` (`P3`) — Spain vs. EU IT Sector Salaries & Labour Costs (`it_sector_nace_j62`: INE ETCL/EES & Eurostat `lc_lci_lev`)
- **Goal:** Introduce official IT-sector wage and hourly labour-cost comparisons between Spain and European peers under NACE Rev.2 / CNAE Section J, strictly separated from occupation-based ISCO counts.
- **Target Components:** `src/domain/sources.py`, `src/ingestion/ine_api.py`, `src/ingestion/eurostat.py`, `src/curation/curator.py`, `src/curation/metrics.py`, `src/presentation/views/report_view.py`, `src/presentation/story/`, `docs/SOURCES.md`, `docs/GUIDE_EN.md`, `docs/GUIDE_ES.md`, and `tests/`.
- **Acceptance Criteria:**
  1. Catalog and ingest official Eurostat `lc_lci_lev` (NACE Rev.2 Section J hourly labour cost levels, EUR/hour, Spain + `EU27_2020` + curated peers + EU-27 ranking) and official INE ETCL/EES Section J series via Tempus3 HTTPS API, strictly tagged `it_sector_nace_j62` with full manifest provenance.
  2. Curate 5-year evolution, YoY `%` (final periods only), CAGR, Spain vs. EU-27 gap, and EU-27 rank with explicit caveats on nominal EUR vs. PPS and Section J scope (never merged with `ict_specialists_isco`).
  3. Render 80-column CLI summary rows and a bilingual HTML chapter with native inline SVG chart, offline fixtures/tests, EN/ES parity, and updated `docs/SOURCES.md` + `docs/GUIDE_EN.md` + `docs/GUIDE_ES.md`.

---

## 🏗️ Architecture

### `ARCH-1` (`P1`) — Preserve Unaffected Snapshots & Local SEPE Files on Selective `sim fetch`
- **Goal:** Stop `FetchService.fetch()` from unconditionally wiping all of `.input/` before ingesting, which currently deletes unaffected sources during `sim fetch --source <name>` and wipes user-supplied local files in `.input/sepe/` before `SepeClient.ingest_local_files()` can read them (contradicting `docs/GUIDE_EN.md` §5).
- **Target Components:** `src/services/fetch_service.py`, `src/ingestion/manifest.py`, `src/cli.py`, `tests/test_fetch_service.py`, and `tests/test_cli.py`.
- **Acceptance Criteria:**
  1. When fetching a subset of sources (`--source ine`, `--source sepe`, `--source eurostat`), only the selected source subdirectory is refreshed (preserving unaffected `.input/<other>/` snapshots and merging their entries in `.input/manifest.json`), unless an explicit `--clean`/`--fresh` flag or full-source fetch replaces them.
  2. Local official SEPE files placed in `.input/sepe/` are preserved and ingested cleanly when running `sim fetch --source sepe` (never deleted prior to `ingest_local_files()`).
  3. Expose optional `--ine-table` (validated against `65134`, `65123`, `79281`) in `sim fetch` so existing `FetchService.fetch(..., ine_table_id=...)` support is accessible from CLI.
  4. Offline deterministic unit tests cover selective refresh preservation, local `.input/sepe/` ingestion, manifest merging, and `--ine-table` validation.

### `ARCH-2` (`P1`) — Reuse HTTP Connections & Bounded Parallel Fetching in Ingestion
- **Goal:** Eliminate per-request TCP/TLS handshakes and sequential bottlenecks when `sim fetch` downloads ~15+ official snapshots (INE + 5-year SEPE `.xls` workbooks + Eurostat).
- **Target Components:** `src/ingestion/http.py`, `src/ingestion/sepe.py`, `src/services/fetch_service.py`, `tests/test_sepe_ingestion.py`, and `tests/test_fetch_service.py`.
- **Acceptance Criteria:**
  1. `OfficialHttpClient` supports context-managed / reusable `httpx.Client` connection pooling across requests while keeping HTTPS-only allowlisting, redirect hop validation, explicit timeouts, and bounded retries intact.
  2. `SepeClient.fetch_occupation_workbooks` and/or `FetchService.fetch` download independent official snapshots using a bounded thread pool (`max_workers <= 4`) while preserving deterministic manifest entry ordering.
  3. Offline tests using mocked `httpx.MockTransport` verify connection reuse, deterministic ordering, and error propagation without live network calls.

---

## 🔗 Cohesion

### `COH-1` (`P2`) — Deduplicate Number Formatters & Tighten Chart/Renderer Type Contracts
- **Goal:** Unify duplicated numeric/delta formatting helpers across Rich CLI and HTML report views and eliminate weak `object` + `assert callable(...)` typing workarounds.
- **Target Components:** `src/presentation/views/common.py`, `src/presentation/views/report_view.py`, `src/presentation/story/renderer.py`, `src/presentation/story/charts.py`, `tests/test_report.py`, and `tests/test_html_report.py`.
- **Acceptance Criteria:**
  1. Extract shared `format_number` / `format_signed` helpers into `src/presentation/views/common.py` and replace duplicate `_fmt_num`/`_fmt`/`_fmt_signed` definitions in `report_view.py` and `renderer.py`.
  2. Replace `y_for_val: object` and `assert callable(y_for_val)` in `src/presentation/story/charts.py` with strict `Callable[[float], float]` typing (zero bare `Any`, Ruff clean).
  3. All existing CLI and HTML report tests pass unchanged with identical output formatting.

---

## 🛡️ Security

### `SEC-1` (`P1`) — Harden `IneMcpClient` Allowlisting, HTML/SVG Escaping Guard & Local Dependency Audit
- **Goal:** Tighten local security boundaries around optional `--ine-mcp` transport, verify XSS safety across inline HTML/SVG rendering, and enforce lean, known-safe dependency bounds locally.
- **Target Components:** `src/ingestion/ine_mcp.py`, `src/security.py`, `src/presentation/story/renderer.py`, `src/presentation/story/charts.py`, `tests/test_ine_ingestion.py`, `tests/test_security.py`, and `tests/test_html_report.py`.
- **Acceptance Criteria:**
  1. `IneMcpClient` validates stdio `mcp_command` executables against safe invocation rules (rejecting empty/shell-metacharacter injection vectors) and warns or validates non-loopback `--ine-mcp-url` hosts cleanly with typed `ValidationError`.
  2. Automated tests verify that adversarial characters (`<script>`, `"</script>"`, quotes, SVG injection payloads) in metadata, URLs, labels, or series titles are strictly escaped in rendered HTML, inline SVG `<title>`/`<desc>`, and embedded i18n `<script>` JSON.
  3. `src/security.py` includes a check verifying `pyproject.toml` dependencies have explicit lower-bound pins and zero unapproved runtime bloat, covered by unit tests.

---

## 📚 Documentation

### `DOC-1` (`P2`) — Sync Bilingual Guides & `SOURCES.md` with Current CLI/SEPE Behavior + Troubleshooting
- **Goal:** Keep `docs/GUIDE_EN.md`, `docs/GUIDE_ES.md`, `docs/SOURCES.md`, and `README.md` 100% accurate with selective `sim fetch`, local SEPE files, `--ine-table`, and common operational troubleshooting.
- **Target Components:** `docs/GUIDE_EN.md`, `docs/GUIDE_ES.md`, `docs/SOURCES.md`, and `README.md`.
- **Acceptance Criteria:**
  1. Update both `docs/GUIDE_EN.md` and `docs/GUIDE_ES.md` with strict EN/ES structural parity covering selective `--source` fetches, local `.input/sepe/` usage, `--ine-table`, and a concise Troubleshooting section (TLS/certs, stale snapshots, provisional `*` markers, SEPE `SKIP` status, `--ine-mcp` connection checks).
  2. Confirm `docs/SOURCES.md` and `README.md` match all CLI flags, taxonomy tags, and dataset codes with zero drift.

---

## 🧹 Simplicity

### `SIMP-1` (`P2`) — Split Monolithic `sepe.py` & `renderer.py` Modules and Remove Dead Code
- **Goal:** Break down the two 850+ LOC monoliths into focused, readable submodules and remove dead presentation code left behind after v1 refactors.
- **Target Components:** `src/ingestion/sepe.py`, `src/presentation/story/renderer.py`, `src/presentation/views/common.py`, `src/presentation/views/__init__.py`, and corresponding tests.
- **Acceptance Criteria:**
  1. Remove dead/unused `render_provenance_table` from `src/presentation/views/common.py` and `__init__.py` (or wire/clean any obsolete references and i18n keys if unused, preserving 100% EN/ES key symmetry).
  2. Split `src/ingestion/sepe.py` (859 LOC) into cohesive units (e.g., discovery vs. tabular/XLS parsing vs. client orchestration) and decompose `src/presentation/story/renderer.py` (863 LOC) into clear chapter/takeaway builders, keeping public imports backwards-compatible.
  3. Every resulting module stays concise (< ~400 LOC), passes Ruff and Pytest offline in < 3 seconds, and maintains strict Python 3.14+ typing.

---

## 🎨 Design

### `DES-1` (`P2`) — Persist HTML Report Preferences, Auto-Theme & Keyboard-Accessible Chart Tooltips
- **Goal:** Elevate the single-page editorial HTML report's usability and WCAG 2.1 AA accessibility without adding external dependencies.
- **Target Components:** `src/presentation/story/scripts.py`, `src/presentation/story/styles.py`, `src/presentation/story/charts.py`, `src/presentation/story/i18n.py`, and `tests/test_html_report.py`.
- **Acceptance Criteria:**
  1. Inline JS detects `prefers-color-scheme: dark` on first open (when no saved preference exists) and safely persists chosen language (`en`/`es`), theme (`light`/`dark`/`high-contrast`), and font scale in `localStorage` (gracefully catching `SecurityError` in sandboxed `file://` contexts).
  2. Inline SVG data points and bars become keyboard-focusable (`tabindex="0"`, `role="img"` / `aria-label`) with a clean, non-overlapping CSS/vanilla-JS focus/hover readout tooltip and screen-reader announcements.
  3. Zero external CDN assets; automated HTML tests verify accessibility attributes, `localStorage` guards, and full EN/ES key symmetry.
