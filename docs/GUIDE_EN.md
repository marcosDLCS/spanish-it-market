# 📘 User Guide — Spanish IT Market (`sim`)

Practical, plain-language guide to installing **Spanish IT Market (`sim`)**, collecting official statistical snapshots, verifying provenance checksums, and interpreting Spanish vs. European IT labour-market indicators truthfully.

> **Spanish version:** [docs/GUIDE_ES.md](GUIDE_ES.md) · **Data catalog:** [docs/SOURCES.md](SOURCES.md)

---

## 1. Overview & Data-Truth Principles

`sim` analyzes the **last 5 years of IT labour-market evolution in Spain compared against Europe** using exclusively unaltered official public data from:

- **INE** (*Instituto Nacional de Estadística*) — Quarterly Labour Force Survey (EPA), table `65134` (CNO-11 ICT occupations `27` & `38` across all sectors).
- **SEPE** (*Servicio Público de Empleo Estatal*) — 5-year *Datos del Paro* `.xls` workbooks (registered unemployment Sheet `1.3` & cumulative contracts Sheet `2.3A`, CNO-11 `27` & `38` across all sectors).
- **Eurostat** — Annual EU-wide ICT specialists (`isoc_sks_itspt`), ICT specialists by sex (`isoc_sks_itsps`), NACE Rev.2 Section J employment (`lfsa_egan2`), and nominal hourly labour costs (`lc_lci_lev`, paired with INE ETCL `6036` under `it_sector_nace_j62`).

Every metric, chart point, table cell, and conclusion in CLI and HTML outputs adheres to three rules:
1. **Zero fabrication or imputation:** Missing or secret values remain `null` / `—`.
2. **Immutable raw snapshots:** Original downloads stay untouched inside `.input/<source>/` and are hashed into `.input/manifest.json` (SHA-256 + UTC timestamp + official URL).
3. **Strict taxonomy separation:** Occupation-based counts (`ict_specialists_isco`) are never merged with sector-based counts (`it_sector_nace_j62`).

---

## 2. Installation & Workspace Layout

### Requirements
- **Python 3.14+** (standard virtual environment recommended).
- Internet access only when running `sim fetch`; `sim doctor`, `sim report`, and `pytest` run 100% offline.

### Setup
```bash
git clone https://github.com/marcosDLCS/spanish-it-market.git
cd spanish-it-market
python3.14 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Runtime Directories (Git-Ignored)
| Folder / File | Purpose | Tracked in Git? |
| :--- | :--- | :--- |
| `.sim_config.json` | Persistent CLI settings (language, rolling window, optional INE MCP config) | No (user-local) |
| `.input/` | Raw official snapshots (`ine/`, `sepe/`, `eurostat/`) and `manifest.json` | No |
| `.curated/` | Derived JSON & taxonomy-separated CSVs (`ict_specialists_isco.csv`, `it_sector_nace_j62.csv`) | No |
| `.output/` | Standalone bilingual HTML storytelling report (`sim_it_market_report.html`) | No |

---

## 3. CLI Workflow Reference

Run bare `sim` at any time to see the 80-column overview banner and command table.

| Command | Common Flags | What It Does |
| :--- | :--- | :--- |
| `sim fetch` | `-s/--source`, `--ine-table`, `--fresh`, `--ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd`, `--sepe-url`, `-y/--years`, `-l/--lang` | Refreshes selected source(s) (preserving unaffected `.input/` snapshots unless `--fresh` is passed) and updates `.input/manifest.json`. |
| `sim doctor` | `--stale-days`, `-l/--lang` | Audits SHA-256 checksums, schemas, staleness, and provisional/incomplete periods without modifying `.input/`. |
| `sim report` | `-l/--lang`, `-o/--output-dir`, `--no-html`, `-y/--years` | Verifies `.input/`, exports `.curated/`, deletes previous `.output/` reports, prints the 80-column Rich summary, and writes `.output/sim_it_market_report.html`. |
| `sim config` | `-l/--lang`, `-y/--years`, `--ine-mcp/--no-ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd` | Inspects or persists defaults in `.sim_config.json`. |
| `sim clean` | `--all`, `-y/--yes` | Removes generated files from `.output/` and `.curated/` (plus `.input/` when `--all` is given). |

Global options: `-V`/`--version`, `-h`/`--help`, `--plain` (pure ASCII boxes without ANSI colors), and `--no-color` (also respects `NO_COLOR`).

### Typical End-to-End Run
```bash
sim config --lang en --years 5
sim fetch
sim doctor
sim report
```

---

## 4. INE Direct Tempus3 API vs. Optional `--ine-mcp` Adapter

By default, `sim fetch` calls the official **INE Tempus3 JSON API** directly over HTTPS (`https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134` — primary 5-year quarterly EPA series for CNO-11 ICT occupations `27` & `38` across all sectors; switch tables explicitly with `--ine-table 65123` for CNAE-2009 or `--ine-table 79281` for CNAE-2025). No extra server or account is required.

If you prefer querying INE through the official open-source [`es-ine/mcp`](https://github.com/es-ine/mcp) server, pass `--ine-mcp`:

- **Local stdio transport (default command `uvx ine-mcp`):**
  ```bash
  sim fetch --source ine --ine-mcp --ine-mcp-cmd "uvx ine-mcp"
  ```
- **Streamable HTTP transport (HTTPS or local loopback `127.0.0.1` / `localhost`):**
  ```bash
  sim fetch --source ine --ine-mcp --ine-mcp-url "http://127.0.0.1:8000/mcp"
  ```

You can also persist this choice with `sim config --ine-mcp`. Regardless of transport, `sim` validates official portal URLs and records `"transport": "ine-mcp"` in `.input/manifest.json`.

---

## 5. Ingesting SEPE Datos del Paro

SEPE publishes monthly official statistical workbooks (`.xls` BIFF8) on `www.sepe.es` and open-data CSV/XLSX files via its Sede Electrónica. When no explicit URL or local file is given, `sim fetch` automatically discovers the last 5 complete December workbooks plus the latest published YTD month for:

- **Registered unemployment** (`ESTADISTICA-DE-EMPLEO.xls` / `ESTAD-STICA_DE_EMPLEO.xls`, Sheet `1.3`, column `PARADOS`, CNO-11 `27` & `38`).
- **Cumulative registered contracts** (`ESTADISTICA_DE_CONTRATOS_ACUM.xls`, Sheet `2.3A`, column `TOTAL`, CNO-11 `27` & `38`).

You can also supply files manually:

1. **Direct allowlisted HTTPS download:**
   ```bash
   sim fetch --source sepe --sepe-url "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/<FILE>.csv"
   ```
   Only HTTPS URLs hosted on official allowlisted domains (`sede.sepe.gob.es`, `www.sepe.es`, `datos.gob.es`) are accepted.
2. **Local official snapshot:** Place downloaded official SEPE `.xls`/`.xlsx`/`.csv` files into `.input/sepe/` and run `sim fetch --source sepe`. Selective fetches preserve existing local SEPE files and unaffected `.input/<other>/` snapshots while merging `.input/manifest.json` (pass `--fresh` to wipe all of `.input/` first). `sim` parses BIFF8 `.xls` natively (stdlib only) and auto-detects CSV encoding/delimiters, recording each file's SHA-256 digest in `.input/manifest.json`.

When neither a URL nor a local file is provided, `sim fetch` cleanly marks SEPE as `SKIP` instead of fabricating figures.

---

## 6. Interpreting Metrics Faithfully

### ICT Specialists vs. IT Sector
- **`ict_specialists_isco` (ISCO-08 / CNO-11):** Counts people *working in IT jobs across every industry* — a software engineer at a bank, retailer, or hospital is included.
  - **CNO-11 `27` (ICT Professionals, ISCO-08 `25`):** Higher-level roles — systems analysts, software/web/multimedia developers (`271`), and database, network, and systems specialists (`272`).
  - **CNO-11 `38` (ICT Technicians, ISCO-08 `35`):** Technical and support roles — IT operations and user support technicians (`381`), computer programming technicians (`382`), and audiovisual, broadcasting, and telecommunications technicians (`383`).
  - Legacy CSV inputs may filter the narrower CNO-11 prefixes `271`, `272`, `381`, `382`; official INE EPA table `65134` and SEPE `.xls` occupation sheets (`1.3` and `2.3A`) publish the complete 2-digit subgroups `27` and `38`.
- **`it_sector_nace_j62` (NACE Rev.2 / CNAE-09 Section J & `62–63`):** Counts *all employees inside IT and communications companies* — including HR, finance, and sales staff at those firms. SEPE filters use CNAE-09 divisions `62` and `63`.

### Provisional, Incomplete & Missing Periods
- **Provisional (`p` / `FK_TipoDato`):** Shown with `*` in the CLI and **hollow markers** in HTML inline SVG charts. Excluded from full-year YoY `%` deltas and CAGR.
- **Incomplete years (`< 12` months in SEPE):** Tagged `incomplete` and kept out of complete-year annual totals.
- **Missing or secret cells (`Secreto: true`):** Displayed as `—` and left blank in SVG lines (never smoothed or filled).

### European Benchmarks & EU-27 Rank
- **`ES` vs. `EU27_2020`:** Measures Spain's gap in percentage points (`pp`) against the EU-27 aggregate.
- **Curated peers:** `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`.
- **Exact EU-27 rank (`#1`–`#27`):** Computed strictly across the 27 EU member states (including `EL` for Greece; **excluding** the `EU27_2020` aggregate).

---

## 7. Step-by-Step Verification & Audit Walkthrough

Follow these four steps to verify any figure shown in the console or HTML report:

1. **Run the integrity auditor:**
   ```bash
   sim doctor
   ```
   Confirm every row shows `SHA: OK`, `Schema: OK`, and note any `stale` or `Prov/Inc` warnings.
2. **Inspect `.input/manifest.json`:**
   Locate the dataset entry (for example `eurostat` / `isoc_sks_itspt`) and note its `sha256`, `retrieved_at`, `local_path`, and `official_url`.
3. **Recompute the file's SHA-256 checksum locally:**
   ```bash
   shasum -a 256 .input/eurostat/eurostat_isoc_sks_itspt.json
   ```
   The digest must match both `.input/manifest.json` and the **Provenance & SHA-256 Verification Appendix** inside `.output/sim_it_market_report.html`.
4. **Cross-check on the official portal:**
   Click the `official_url` link directly under the chart, table, or appendix row to inspect the live INE, SEPE, or Eurostat publication yourself.

---

## 8. Troubleshooting

| Symptom | Likely Cause | Resolution |
| :--- | :--- | :--- |
| **TLS / SSL certificate error** | Outdated system CA bundle or corporate proxy | Ensure `certifi` is installed inside `.venv` (`pip install -U certifi`) and retry `sim fetch`. |
| **Stale snapshot warning in `sim doctor`** | Snapshot older than `--stale-days` (default `35`) | Re-run `sim fetch` (or `--source <name>` for one provider) or adjust `--stale-days` if intentionally auditing an archive. |
| **Asterisk `*` / hatched bar on latest period** | Official provisional (`p`) or incomplete YTD (`month < 12`) release | Expected data-truth marker: those periods remain visible for transparency and are excluded from full-year YoY `%` and CAGR. |
| **SEPE shows `SKIP`** | No official URL discovered, offline run, or empty `.input/sepe/` | Pass `--sepe-url <HTTPS_URL>` from an allowlisted domain or copy official `.xls`/`.xlsx`/`.csv` files into `.input/sepe/` and run `sim fetch --source sepe`. |
| **`--ine-mcp` connection or command error** | Missing executable, shell metacharacters, embedded credentials, or non-loopback HTTP URL | Verify `uvx ine-mcp` works standalone, avoid shell operators (`;`, `|`, `&`, `$(...)`), and use HTTPS or loopback HTTP (`127.0.0.1` / `localhost`) for `--ine-mcp-url`. |
| **HTML report preferences do not persist** | Browser blocks `localStorage` on `file://` origins | Safe fallback is built in: toggles still work for the current session without errors, and initial theme respects `prefers-color-scheme: dark`. |
