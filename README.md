# 📊 Spanish IT Market (`sim`)

> Python CLI tool and reporting engine analyzing the **last 5 years of IT labour-market evolution in Spain vs. Europe**, backed exclusively by official public datasets from **INE**, **SEPE (Datos del Paro)**, and **Eurostat**.

[![Python](https://img.shields.io/badge/Python-3.14+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-2026.12.026-blue.svg)](pyproject.toml)
[![CLI Framework](https://img.shields.io/badge/CLI-Typer-009688?style=flat)](https://typer.tiangolo.com/)
[![Terminal UI](https://img.shields.io/badge/UI-Rich-E9573F?style=flat)](https://rich.readthedocs.io/)
[![Code Style: Ruff](https://img.shields.io/badge/Code%20Style-Ruff-000000?style=flat&logo=ruff&logoColor=white)](https://astral.sh/ruff)
[![Pre-commit](https://img.shields.io/badge/Pre--commit-Enabled-brightgreen?style=flat&logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

- [📚 Official Data Sources & Methodology](docs/SOURCES.md) — exact table IDs, filters, URLs, and caveats
- [📘 User Guide (English)](docs/GUIDE_EN.md) | [Guía de Usuario (Español)](docs/GUIDE_ES.md)
- [🤝 Contributing Guide](CONTRIBUTING.md) — Ruff, Pytest, CalVer, and security checks
- [📋 Project Backlog](BACKLOG.md) | [🤖 Agent Guide](AGENTS.md)

---

## 🎯 Core Principles

1. **Zero Fabrication or Extrapolation:** Every number, chart point, table cell, and conclusion traces back to an unaltered official snapshot in `.input/` recorded with its SHA-256 checksum, UTC retrieval timestamp, and official URL in `.input/manifest.json`.
2. **Strict Taxonomy Separation:** Keeps **ICT Specialists across all industries** (`ict_specialists_isco`: Eurostat ISCO-08 / Spanish CNO-11 **`27`** ICT Professionals & **`38`** ICT Technicians) strictly separate from **IT Sector employment & unemployment** (`it_sector_nace_j62`: NACE Rev.2 / CNAE-09 Section J & divisions `62–63`).
3. **European Benchmark Set:** Compares Spain (`ES`) against the EU-27 aggregate (`EU27_2020`), curated peers (`DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`), and all 27 EU member states strictly to compute Spain's exact EU-27 ranking.
4. **Accessible, Zero-Bloat Outputs:** 80-column `NO_COLOR`/plain-safe Rich console views and a 100% self-contained bilingual (EN/ES) single-page HTML report with native inline SVG charts, Light / Dark / High-Contrast themes, font scaling, and zero external CDN dependencies.

---

## ⚡ Quick Start

### 1. Install
```bash
git clone https://github.com/marcosDLCS/spanish-it-market.git
cd spanish-it-market
python3.14 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Fetch, Audit, and Report
```bash
sim fetch                          # Download INE EPA 65134 + SEPE 5y .xls + Eurostat
sim fetch --ine-mcp                # Optional: fetch INE via es-ine/mcp adapter
sim fetch --sepe-url <HTTPS_URL>   # Optional: override SEPE with explicit CSV/XLSX URL
sim doctor                         # Verify SHA-256 checksums, schemas, and staleness
sim report                         # Render 80-col summary + export .output/ HTML report
```

---

## 📖 Command Overview

| Command | Key Options | Purpose |
| :--- | :--- | :--- |
| `sim fetch` | `-s/--source`, `--ine-table`, `--fresh`, `--ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd`, `--sepe-url`, `-y/--years`, `-l/--lang` | Refresh selected source(s) (preserving unaffected `.input/` snapshots) and update `.input/manifest.json` |
| `sim doctor` | `--stale-days`, `-l/--lang` | Audit manifests, SHA-256 digests, schemas, staleness, and partial periods |
| `sim report` | `-l/--lang`, `-o/--output-dir`, `--no-html`, `-y/--years` | Curate `.curated/`, remove prior `.output/` reports, render CLI summary & export HTML |
| `sim config` | `-l/--lang`, `-y/--years`, `--ine-mcp/--no-ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd` | Inspect or update persistent settings in `.sim_config.json` |
| `sim clean` | `--all`, `-y/--yes` | Remove generated files from `.output/`, `.curated/`, and optionally `.input/` |

Global flags: `-V`/`--version`, `-h`/`--help`, `--plain`, `--no-color`.

---

## 📁 Untracked Runtime Directories

All downloaded raw data, intermediate metrics, and generated reports stay outside version control:

- `.input/` — unaltered official snapshots (`ine/`, `sepe/`, `eurostat/`) and `manifest.json`.
- `.curated/` — `curated_dataset.json`, `ict_specialists_isco.csv`, and `it_sector_nace_j62.csv`.
- `.output/` — standalone bilingual `sim_it_market_report.html`.

See [docs/SOURCES.md](docs/SOURCES.md) for exact dataset URLs, methodology caveats, and SHA-256 verification steps.
