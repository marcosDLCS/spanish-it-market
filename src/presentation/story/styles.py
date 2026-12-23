"""Editorial WCAG 2.1 AA CSS themes, inline SVG favicon, and print styles for sim."""

from __future__ import annotations

from typing import Final
from urllib.parse import quote

SIM_FAVICON_SVG: Final[str] = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    "<defs>"
    '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#0f172a"/>'
    '<stop offset="100%" stop-color="#0369a1"/>'
    "</linearGradient>"
    "</defs>"
    '<rect width="64" height="64" rx="14" fill="url(#bg)"/>'
    '<rect x="13" y="34" width="8" height="17" rx="2" fill="#38bdf8"/>'
    '<rect x="28" y="24" width="8" height="27" rx="2" fill="#34d399"/>'
    '<rect x="43" y="14" width="8" height="37" rx="2" fill="#fbbf24"/>'
    '<polyline points="17,30 32,20 47,12" fill="none" stroke="#f8fafc" '
    'stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="47" cy="12" r="3.5" fill="#f8fafc"/>'
    "</svg>"
)

SIM_FAVICON_DATA_URI: Final[str] = "data:image/svg+xml," + quote(SIM_FAVICON_SVG, safe="")

SIM_CSS_STYLES: Final[str] = """
:root {
  font-size: 16px;
  --bg-base: #fafaf7;
  --bg-surface: #ffffff;
  --bg-subtle: #f1f5f9;
  --border-subtle: #e2e8f0;
  --border-strong: #cbd5e1;
  --text-main: #0f172a;
  --text-muted: #334155;
  --text-dim: #475569;
  --accent-es: #0369a1;
  --accent-eu: #047857;
  --accent-warn: #b45309;
  --accent-nace: #6d28d9;
  --focus-ring: 0 0 0 3px rgba(3, 105, 161, 0.55);
  --shadow-card: 0 4px 20px -4px rgba(15, 23, 42, 0.08);
  --font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace;
}
[data-font-scale="sm"] { font-size: 14.5px; }
[data-font-scale="md"] { font-size: 16px; }
[data-font-scale="lg"] { font-size: 18px; }
[data-font-scale="xl"] { font-size: 20px; }

[data-theme="dark"] {
  --bg-base: #0b1120;
  --bg-surface: #111827;
  --bg-subtle: #1e293b;
  --border-subtle: rgba(148, 163, 184, 0.22);
  --border-strong: rgba(148, 163, 184, 0.4);
  --text-main: #f8fafc;
  --text-muted: #cbd5e1;
  --text-dim: #94a3b8;
  --accent-es: #38bdf8;
  --accent-eu: #34d399;
  --accent-warn: #fbbf24;
  --accent-nace: #c4b5fd;
  --shadow-card: 0 10px 30px -8px rgba(0, 0, 0, 0.5);
}

[data-theme="high-contrast"] {
  --bg-base: #000000;
  --bg-surface: #0a0a0a;
  --bg-subtle: #1a1a1a;
  --border-subtle: #ffffff;
  --border-strong: #ffff00;
  --text-main: #ffffff;
  --text-muted: #ffffff;
  --text-dim: #f5f5f5;
  --accent-es: #00e5ff;
  --accent-eu: #00ff99;
  --accent-warn: #ffff00;
  --accent-nace: #e0b3ff;
  --focus-ring: 0 0 0 3px #ffff00;
  --shadow-card: none;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg-base);
  color: var(--text-main);
  font-family: var(--font-sans);
  line-height: 1.55;
}
.skip-link {
  position: absolute;
  left: -9999px;
  top: 0;
  background: var(--accent-es);
  color: #fff;
  padding: 0.5rem 1rem;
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
:focus-visible { outline: none; box-shadow: var(--focus-ring); border-radius: 4px; }

.chapter-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin: 0 0 1.25rem;
}
.nav-pill {
  display: inline-block;
  text-decoration: none;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.3rem 0.72rem;
  border-radius: 999px;
  background: var(--bg-surface);
  color: var(--text-main);
  border: 1px solid var(--border-strong);
}
.nav-pill:hover { border-color: var(--accent-es); color: var(--accent-es); }

.data-details {
  margin-top: 0.75rem;
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 0.45rem 0.75rem;
  background: var(--bg-subtle);
}
.data-details summary {
  cursor: pointer;
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-main);
}
.data-details[open] summary { margin-bottom: 0.45rem; }

.toolbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.65rem 1rem;
}
.toolbar-inner {
  max-width: 1060px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  align-items: center;
  justify-content: space-between;
}
.brand { font-weight: 700; letter-spacing: -0.01em; font-size: 0.98rem; }
.controls { display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }
.btn-group {
  display: inline-flex;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  overflow: hidden;
}
.btn {
  background: var(--bg-surface);
  color: var(--text-main);
  border: 0;
  padding: 0.32rem 0.62rem;
  font-size: 0.8rem;
  cursor: pointer;
  font-family: inherit;
}
.btn + .btn { border-left: 1px solid var(--border-subtle); }
.btn.active { background: var(--accent-es); color: #ffffff; font-weight: 600; }
.btn-standalone {
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  padding: 0.32rem 0.7rem;
}

main { max-width: 1060px; margin: 0 auto; padding: 1.5rem 1rem 3rem; }
.hero {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 16px;
  padding: 1.6rem;
  box-shadow: var(--shadow-card);
  margin-bottom: 1.5rem;
}
.hero h1 { margin: 0 0 0.4rem; font-size: 1.85rem; line-height: 1.2; }
.hero p { margin: 0; color: var(--text-muted); max-width: 72ch; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.9rem;
  margin-top: 1.25rem;
}
.kpi-card {
  background: var(--bg-subtle);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  padding: 0.9rem 1rem;
}
.kpi-label { font-size: 0.78rem; color: var(--text-dim); text-transform: uppercase; letter-spacing: 0.04em; }
.kpi-value { font-size: 1.55rem; font-weight: 700; margin: 0.25rem 0; }
.kpi-meta { font-size: 0.78rem; color: var(--text-muted); }

section.chapter {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 16px;
  padding: 1.4rem 1.5rem;
  margin-bottom: 1.35rem;
  box-shadow: var(--shadow-card);
}
.chapter-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}
.chapter-header h2 { margin: 0; font-size: 1.3rem; }
.badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  font-family: var(--font-mono);
  border: 1px solid var(--border-strong);
  background: var(--bg-subtle);
}
.badge-isco { color: var(--accent-es); border-color: var(--accent-es); }
.badge-nace { color: var(--accent-nace); border-color: var(--accent-nace); }
.source-line {
  font-size: 0.8rem;
  color: var(--text-dim);
  margin: 0.65rem 0 0;
  padding-top: 0.55rem;
  border-top: 1px dashed var(--border-subtle);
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
  margin: 0.85rem 0;
}
.chart-wrap svg {
  display: block;
  width: 100%;
  max-width: 960px;
  height: auto;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 0.35rem;
}
.legend-swatch {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 50%;
  margin-right: 0.3rem;
  vertical-align: middle;
}
.legend-hollow {
  background: var(--bg-surface);
  border: 2.5px solid var(--accent-es);
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin-top: 0.75rem;
}
table.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
  margin-top: 0.75rem;
}
.table-wrap table.data-table { margin-top: 0; }
.wrap-cell { overflow-wrap: anywhere; word-break: break-word; }
table.data-table th, table.data-table td {
  padding: 0.45rem 0.55rem;
  border-bottom: 1px solid var(--border-subtle);
  text-align: left;
}
table.data-table th.num, table.data-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.data-table tr.row-es { background: rgba(3, 105, 161, 0.08); font-weight: 600; }
table.data-table tr.row-eu { background: rgba(4, 120, 87, 0.07); }
.mono { font-family: var(--font-mono); font-size: 0.78rem; }
footer {
  max-width: 1060px;
  margin: 0 auto 2rem;
  padding: 0 1rem;
  font-size: 0.8rem;
  color: var(--text-dim);
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  * { transition: none !important; animation: none !important; }
}
@media print {
  .toolbar, .skip-link, .chapter-nav { display: none !important; }
  body { background: #fff; color: #000; }
  section.chapter, .hero { break-inside: avoid; box-shadow: none; border: 1px solid #94a3b8; }
}
"""
