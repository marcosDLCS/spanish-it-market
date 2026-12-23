# Contributing to Spanish IT Market (`sim`)

## 🛠️ Development Standards

- **Language & Typing:** Universal English codebase (comments, identifiers, tests, commits) with strict EN/ES parity for user-facing CLI strings, HTML reports, and bilingual guides. Enforce strict Python 3.14+ typing (`X | Y` union syntax, frozen dataclasses, zero bare `Any`).
- **Code Quality:** Lint and format with [Ruff](https://astral.sh/ruff):
  ```bash
  .venv/bin/ruff check --fix . && .venv/bin/ruff format .
  ```
- **Offline Testing:** Every change must be covered by deterministic offline tests in `tests/` (zero live network access):
  ```bash
  .venv/bin/pytest -q
  ```
- **Conventional Commits:** Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `perf:`, `refactor:`, `docs:`, `chore:`).
- **Calendar Versioning (CalVer):** Bump `YYYY.MM.NNN` on every commit:
  ```bash
  .venv/bin/python -m src.version bump
  .venv/bin/python -m src.version check
  ```
- **Project Backlog:** Track pending work in [`BACKLOG.md`](BACKLOG.md) under the 7 categories (`Features`, `Architecture`, `Cohesion`, `Security`, `Documentation`, `Simplicity`, `Design`; max 2 tasks per category). Remove completed items immediately.

## 🔒 Repository Hygiene & Data Provenance

- **No Tracked Runtime Data:** Never commit files inside `.input/`, `.curated/`, `.output/`, or `.venv/`.
- **Official HTTPS Allowlist:** All HTTP ingestion must use HTTPS and target allowlisted official INE, SEPE, and Eurostat hostnames defined in `src/domain/sources.py`.
- **Hygiene Harness:** Run before pushing (also enforced by the pre-commit hook):
  ```bash
  .venv/bin/python -m src.security            # Full scan (workspace & git history)
  .venv/bin/python -m src.security --staged   # Pre-commit staged diff scan
  ```
