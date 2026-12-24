"""Editorial broadsheet CSS themes (FT / El País Datos aesthetic), favicon, and print rules."""

from __future__ import annotations

from typing import Final
from urllib.parse import quote

SIM_FAVICON_SVG: Final[str] = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" fill="#171614"/>'
    '<rect x="6" y="6" width="52" height="2" fill="#f6f1e7"/>'
    '<rect x="13" y="34" width="9" height="19" fill="#b8321a"/>'
    '<rect x="27" y="24" width="9" height="29" fill="#145c5e"/>'
    '<rect x="41" y="15" width="9" height="38" fill="#f6f1e7"/>'
    '<line x1="10" y1="53" x2="54" y2="53" stroke="#f6f1e7" stroke-width="2"/>'
    "</svg>"
)

SIM_FAVICON_DATA_URI: Final[str] = "data:image/svg+xml," + quote(SIM_FAVICON_SVG, safe="")

SIM_CSS_STYLES: Final[str] = """
:root {
  font-size: 16px;
  --bg-base: #f6f1e7;
  --bg-surface: #f6f1e7;
  --surface-elevated: #efe8da;
  --bg-subtle: #e7dfd0;
  --toolbar-bg: rgba(246, 241, 231, 0.94);
  --border-subtle: #d4cab7;
  --border-strong: #1c1a17;
  --grid-line: #ddd4c3;
  --text-main: #171614;
  --text-muted: #3d3933;
  --text-dim: #575148;
  --accent-es: #b8321a;
  --accent-es-soft: rgba(184, 50, 26, 0.11);
  --accent-eu: #145c5e;
  --accent-eu-soft: rgba(20, 92, 94, 0.11);
  --accent-warn: #8c5209;
  --accent-warn-soft: #ede1c5;
  --accent-nace: #4a3f5c;
  --bar-peer: #8f8676;
  --focus-ring: 0 0 0 2px #f6f1e7, 0 0 0 4px #b8321a;
  --font-serif: 'Iowan Old Style', 'Palatino Linotype', 'Book Antiqua', Palatino, Georgia, 'Times New Roman', serif;
  --font-sans: -apple-system, BlinkMacSystemFont, 'Avenir Next', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace;
}
[data-font-scale="sm"] { font-size: 14.5px; }
[data-font-scale="md"] { font-size: 16px; }
[data-font-scale="lg"] { font-size: 18px; }
[data-font-scale="xl"] { font-size: 20px; }

[data-theme="dark"] {
  --bg-base: #131210;
  --bg-surface: #131210;
  --surface-elevated: #1c1a17;
  --bg-subtle: #26231e;
  --toolbar-bg: rgba(19, 18, 16, 0.94);
  --border-subtle: #322e28;
  --border-strong: #d8cfc0;
  --grid-line: #292621;
  --text-main: #f3ede2;
  --text-muted: #cbc2b4;
  --text-dim: #a39a8b;
  --accent-es: #e26d53;
  --accent-es-soft: rgba(226, 109, 83, 0.16);
  --accent-eu: #4fa9a7;
  --accent-eu-soft: rgba(79, 169, 167, 0.16);
  --accent-warn: #e0a64b;
  --accent-warn-soft: rgba(224, 166, 75, 0.16);
  --accent-nace: #b8a5d6;
  --bar-peer: #736b5f;
  --focus-ring: 0 0 0 2px #131210, 0 0 0 4px #e26d53;
}

[data-theme="high-contrast"] {
  --bg-base: #000000;
  --bg-surface: #000000;
  --surface-elevated: #0f0f0f;
  --bg-subtle: #1a1a1a;
  --toolbar-bg: #000000;
  --border-subtle: #ffffff;
  --border-strong: #ffff00;
  --grid-line: rgba(255, 255, 255, 0.35);
  --text-main: #ffffff;
  --text-muted: #ffffff;
  --text-dim: #f5f5f5;
  --accent-es: #ff8c66;
  --accent-es-soft: rgba(255, 140, 102, 0.22);
  --accent-eu: #33ffd6;
  --accent-eu-soft: rgba(51, 255, 214, 0.2);
  --accent-warn: #ffff00;
  --accent-warn-soft: rgba(255, 255, 0, 0.22);
  --accent-nace: #e6ccff;
  --bar-peer: #c8c8c8;
  --focus-ring: 0 0 0 3px #ffff00;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg-base);
  color: var(--text-main);
  font-family: var(--font-sans);
  line-height: 1.58;
  -webkit-font-smoothing: antialiased;
}
.skip-link {
  position: absolute;
  left: -9999px;
  top: 0;
  background: var(--border-strong);
  color: var(--bg-base);
  padding: 0.5rem 1rem;
  font-weight: 700;
  z-index: 1000;
}
.skip-link:focus { left: 0.5rem; top: 0.5rem; }
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
:focus-visible { outline: none; box-shadow: var(--focus-ring); }

/* Slim archival top utility strip */
.toolbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--toolbar-bg);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.5rem 1.25rem;
}
.toolbar-inner {
  max-width: 1040px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  align-items: center;
  justify-content: space-between;
}
.brand {
  font-family: var(--font-sans);
  font-weight: 700;
  font-size: 0.72rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--text-main);
}
.controls { display: flex; flex-wrap: wrap; gap: 0.45rem; align-items: center; }
.btn-group {
  display: inline-flex;
  border: 1px solid var(--border-subtle);
  border-radius: 2px;
  overflow: hidden;
}
.btn {
  background: transparent;
  color: var(--text-muted);
  border: 0;
  padding: 0.26rem 0.58rem;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  cursor: pointer;
  font-family: var(--font-sans);
  transition: background 0.14s ease, color 0.14s ease;
}
.btn:hover { background: var(--surface-elevated); color: var(--text-main); }
.btn + .btn { border-left: 1px solid var(--border-subtle); }
.btn.active { background: var(--text-main); color: var(--bg-base); }
.btn-standalone {
  border: 1px solid var(--border-subtle);
  border-radius: 2px;
  padding: 0.26rem 0.65rem;
}

main { max-width: 1040px; margin: 0 auto; padding: 1.35rem 1.25rem 3.5rem; }

/* Broadsheet horizontal contents bar */
.chapter-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.2rem;
  padding: 0.55rem 0;
  margin: 0 0 1.75rem;
  border-top: 1px solid var(--border-strong);
  border-bottom: 1px solid var(--border-subtle);
}
.nav-pill {
  display: inline-block;
  text-decoration: none;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 0.2rem 0;
  color: var(--text-muted);
  border-bottom: 2px solid transparent;
  transition: color 0.14s ease, border-color 0.14s ease;
}
.nav-pill:hover { color: var(--accent-es); border-bottom-color: var(--accent-es); }

/* Newspaper masthead */
.hero {
  background: transparent;
  border-top: 3px double var(--border-strong);
  border-bottom: 1px solid var(--border-strong);
  padding: 1.35rem 0 1.6rem;
  margin-bottom: 2.3rem;
}
.masthead-meta {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  color: var(--accent-es);
  padding-bottom: 0.75rem;
  margin-bottom: 0.9rem;
  border-bottom: 1px solid var(--border-subtle);
}
.masthead-meta .edition { color: var(--text-dim); font-weight: 600; }
.hero-eyebrow {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  color: var(--accent-es);
}
.hero h1 {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: clamp(2rem, 3.8vw, 3.05rem);
  line-height: 1.07;
  letter-spacing: -0.02em;
  margin: 0 0 0.7rem;
  max-width: 24ch;
}
.hero p.hero-deck {
  font-family: var(--font-serif);
  font-size: 1.08rem;
  line-height: 1.5;
  color: var(--text-muted);
  margin: 0;
  max-width: 68ch;
}

/* Ledger-style KPI strip separated strictly by ink hairlines */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 0;
  margin-top: 1.65rem;
  border-top: 1px solid var(--border-strong);
  border-bottom: 1px solid var(--border-subtle);
}
.kpi-card {
  padding: 0.95rem 1rem 0.9rem 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  border-top: 2px solid var(--accent-es);
  margin-top: -1px;
}
.kpi-card + .kpi-card {
  border-left: 1px solid var(--border-subtle);
  padding-left: 1rem;
}
.kpi-card.kpi-eu { border-top-color: var(--accent-eu); }
.kpi-card.kpi-rank { border-top-color: var(--text-main); }
.kpi-card.kpi-ine { border-top-color: var(--accent-es); }
.kpi-card.kpi-sepe { border-top-color: var(--accent-warn); }
.kpi-label {
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--text-dim);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}
.kpi-value {
  font-family: var(--font-serif);
  font-size: 1.95rem;
  font-weight: 700;
  line-height: 1.12;
  margin: 0.3rem 0 0.25rem;
  font-variant-numeric: tabular-nums lining-nums;
  letter-spacing: -0.02em;
}
.kpi-meta { font-size: 0.76rem; color: var(--text-muted); margin: 0; font-variant-numeric: tabular-nums; }

/* Editorial chapters directly on archival paper */
section.chapter {
  background: transparent;
  border-top: 2px solid var(--border-strong);
  padding: 1.25rem 0 2.15rem;
  margin-bottom: 0.5rem;
}
.chapter-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem 1rem;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 0.55rem;
}
.chapter-title-wrap { flex: 1 1 320px; }
.chapter-kicker {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent-es);
  margin: 0 0 0.2rem;
}
.chapter-header h2 {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: clamp(1.38rem, 2.2vw, 1.72rem);
  line-height: 1.18;
  letter-spacing: -0.015em;
  margin: 0;
}
.badge {
  display: inline-block;
  font-size: 0.69rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 0.15rem 0;
  border-bottom: 1.5px solid var(--border-subtle);
  color: var(--text-dim);
}
.badge-isco { color: var(--accent-es); border-bottom-color: var(--accent-es); }
.badge-nace { color: var(--accent-nace); border-bottom-color: var(--accent-nace); }

/* 1-sentence editorial takeaway leading each chapter */
.takeaway {
  font-family: var(--font-serif);
  font-size: 1.04rem;
  line-height: 1.48;
  color: var(--text-main);
  margin: 0.65rem 0 1.15rem;
  padding: 0.1rem 0 0.1rem 0.9rem;
  border-left: 3px solid var(--accent-es);
  max-width: 72ch;
}

/* Framed chart sub-sections without rounded SaaS boxes */
.chart-card {
  background: transparent;
  border-top: 1px solid var(--border-subtle);
  padding: 1.15rem 0 1.25rem;
  margin: 0.6rem 0 0.9rem;
}
.chart-card-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}
.chart-card h3 {
  font-family: var(--font-serif);
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}
.meta-pills { display: flex; flex-wrap: wrap; gap: 0.35rem 0.85rem; align-items: center; }
.meta-pill {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 0.08rem;
  font-variant-numeric: tabular-nums;
}

.chart-note {
  font-size: 0.8rem;
  color: var(--text-dim);
  margin: 0.45rem 0 0.65rem;
  max-width: 76ch;
}

/* CNO-11 marginalia glossary */
.cno-glossary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.15rem;
  margin: 0.95rem 0 1.1rem;
  padding: 0.85rem 0;
  border-top: 1px solid var(--border-subtle);
  border-bottom: 1px solid var(--border-subtle);
}
.cno-card {
  background: transparent;
  border-left: 3px solid var(--accent-es);
  padding: 0.1rem 0 0.1rem 0.85rem;
}
.cno-card.cno-38 { border-left-color: var(--accent-eu); }
.cno-code {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--accent-es);
  margin-bottom: 0.2rem;
}
.cno-card.cno-38 .cno-code { color: var(--accent-eu); }
.cno-title {
  font-family: var(--font-serif);
  font-size: 0.96rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.2rem;
}
.cno-desc { font-size: 0.8rem; color: var(--text-muted); margin: 0; line-height: 1.46; }

.source-line {
  font-size: 0.76rem;
  color: var(--text-dim);
  margin: 0.9rem 0 0;
  padding-top: 0.5rem;
  border-top: 1px dotted var(--border-subtle);
  overflow-wrap: anywhere;
}
.ext-link {
  color: var(--accent-es);
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 2px;
  white-space: nowrap;
}

.chart-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 0.45rem 0;
}
.chart-wrap svg {
  display: block;
  width: 100%;
  max-width: 980px;
  height: auto;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem 1.2rem;
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-top: 0.35rem;
}
.legend-swatch {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  margin-right: 0.35rem;
  vertical-align: middle;
}
.legend-hollow {
  background: var(--bg-surface);
  border: 2px solid var(--accent-es);
}
.legend-bar-swatch {
  display: inline-block;
  width: 13px;
  height: 9px;
  margin-right: 0.35rem;
  vertical-align: middle;
}
.legend-bar-hatch {
  background: repeating-linear-gradient(
    -45deg,
    var(--accent-warn-soft),
    var(--accent-warn-soft) 3px,
    rgba(140, 82, 9, 0.4) 3px,
    rgba(140, 82, 9, 0.4) 4.5px
  );
  border: 1.5px solid var(--accent-warn);
}

/* Minimal disclosure for underlying data tables */
.data-details {
  margin-top: 0.85rem;
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.55rem;
}
.data-details summary {
  cursor: pointer;
  font-size: 0.77rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--accent-es);
}
.data-details[open] summary { margin-bottom: 0.55rem; }

/* Classic booktabs statistical tables */
.table-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin-top: 0.75rem;
  border-top: 1.5px solid var(--border-strong);
  border-bottom: 1.5px solid var(--border-strong);
}
.data-details .table-wrap { margin-top: 0.35rem; }
table.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.84rem;
  margin: 0;
}
.wrap-cell { overflow-wrap: anywhere; word-break: break-word; }
table.data-table thead th {
  background: transparent;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--text-dim);
  padding: 0.55rem 0.6rem;
  border-bottom: 1px solid var(--border-strong);
  text-align: left;
  white-space: nowrap;
}
table.data-table td {
  padding: 0.46rem 0.6rem;
  border-bottom: 1px solid var(--border-subtle);
  text-align: left;
}
table.data-table tbody tr:last-child td { border-bottom: 0; }
table.data-table tbody tr:hover { background: var(--surface-elevated); }
table.data-table th.num, table.data-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.data-table tr.row-es { background: var(--accent-es-soft); font-weight: 700; }
table.data-table tr.row-eu { background: var(--accent-eu-soft); font-weight: 700; }
.mono { font-family: var(--font-mono); font-size: 0.77rem; }

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: lowercase;
  white-space: nowrap;
}
.status-pill::before {
  content: '';
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}
.status-final { color: var(--accent-eu); }
.status-partial { color: var(--accent-warn); }
.status-missing { color: var(--text-dim); }

.chart-point { cursor: pointer; }
.chart-point:focus-visible {
  outline: 2.5px solid var(--accent-eu);
  outline-offset: 2px;
}
.chart-tooltip {
  position: fixed;
  z-index: 1200;
  pointer-events: none;
  padding: 0.36rem 0.62rem;
  border-radius: 4px;
  background: var(--bg-surface);
  color: var(--text-main);
  border: 1px solid var(--border-strong);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.16);
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  line-height: 1.3;
  max-width: 280px;
}
.chart-tooltip[hidden] { display: none; }

footer {
  max-width: 1040px;
  margin: 0 auto 2.5rem;
  padding: 1rem 1.25rem 0;
  border-top: 3px double var(--border-strong);
  font-size: 0.77rem;
  color: var(--text-dim);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
}
footer p { margin: 0; }

@media (max-width: 720px) {
  .kpi-card + .kpi-card { border-left: 0; padding-left: 0; }
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  * { transition: none !important; animation: none !important; }
}
@media print {
  .toolbar, .skip-link, .chapter-nav, .chart-tooltip { display: none !important; }
  body { background: #fff; color: #000; }
  section.chapter, .chart-card, .cno-glossary { break-inside: avoid; }
}
"""
