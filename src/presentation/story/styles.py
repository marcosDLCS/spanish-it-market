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
  --bg-base: #f4f6f9;
  --bg-surface: #ffffff;
  --surface-elevated: #f8fafc;
  --bg-subtle: #f1f5f9;
  --toolbar-bg: rgba(255, 255, 255, 0.88);
  --border-subtle: #e2e8f0;
  --border-strong: #cbd5e1;
  --grid-line: #e2e8f0;
  --text-main: #0f172a;
  --text-muted: #334155;
  --text-dim: #475569;
  --accent-es: #0369a1;
  --accent-es-soft: rgba(3, 105, 161, 0.12);
  --accent-eu: #047857;
  --accent-eu-soft: rgba(4, 120, 87, 0.12);
  --accent-warn: #b45309;
  --accent-warn-soft: #fef3c7;
  --accent-nace: #6d28d9;
  --bar-peer: #64748b;
  --focus-ring: 0 0 0 3px rgba(3, 105, 161, 0.55);
  --shadow-card: 0 6px 24px -8px rgba(15, 23, 42, 0.08), 0 1px 3px rgba(15, 23, 42, 0.04);
  --font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace;
}
[data-font-scale="sm"] { font-size: 14.5px; }
[data-font-scale="md"] { font-size: 16px; }
[data-font-scale="lg"] { font-size: 18px; }
[data-font-scale="xl"] { font-size: 20px; }

[data-theme="dark"] {
  --bg-base: #090e1a;
  --bg-surface: #111827;
  --surface-elevated: #172033;
  --bg-subtle: #1e293b;
  --toolbar-bg: rgba(17, 24, 39, 0.88);
  --border-subtle: rgba(148, 163, 184, 0.2);
  --border-strong: rgba(148, 163, 184, 0.38);
  --grid-line: rgba(148, 163, 184, 0.16);
  --text-main: #f8fafc;
  --text-muted: #cbd5e1;
  --text-dim: #94a3b8;
  --accent-es: #38bdf8;
  --accent-es-soft: rgba(56, 189, 248, 0.16);
  --accent-eu: #34d399;
  --accent-eu-soft: rgba(52, 211, 153, 0.16);
  --accent-warn: #fbbf24;
  --accent-warn-soft: rgba(251, 191, 36, 0.16);
  --accent-nace: #c4b5fd;
  --bar-peer: #64748b;
  --shadow-card: 0 12px 32px -10px rgba(0, 0, 0, 0.55);
}

[data-theme="high-contrast"] {
  --bg-base: #000000;
  --bg-surface: #0a0a0a;
  --surface-elevated: #141414;
  --bg-subtle: #1a1a1a;
  --toolbar-bg: #000000;
  --border-subtle: #ffffff;
  --border-strong: #ffff00;
  --grid-line: rgba(255, 255, 255, 0.35);
  --text-main: #ffffff;
  --text-muted: #ffffff;
  --text-dim: #f5f5f5;
  --accent-es: #00e5ff;
  --accent-es-soft: rgba(0, 229, 255, 0.2);
  --accent-eu: #00ff99;
  --accent-eu-soft: rgba(0, 255, 153, 0.2);
  --accent-warn: #ffff00;
  --accent-warn-soft: rgba(255, 255, 0, 0.22);
  --accent-nace: #e0b3ff;
  --bar-peer: #cccccc;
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

.toolbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--toolbar-bg);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.65rem 1rem;
}
.toolbar-inner {
  max-width: 1080px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  align-items: center;
  justify-content: space-between;
}
.brand { font-weight: 700; letter-spacing: -0.015em; font-size: 0.96rem; }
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
  padding: 0.32rem 0.64rem;
  font-size: 0.79rem;
  font-weight: 500;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s ease, color 0.15s ease;
}
.btn:hover { background: var(--bg-subtle); }
.btn + .btn { border-left: 1px solid var(--border-subtle); }
.btn.active { background: var(--accent-es); color: #ffffff; font-weight: 600; }
[data-theme="dark"] .btn.active,
[data-theme="high-contrast"] .btn.active { color: #000000; }
.btn-standalone {
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  padding: 0.32rem 0.72rem;
}

main { max-width: 1080px; margin: 0 auto; padding: 1.4rem 1rem 3rem; }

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
  padding: 0.34rem 0.78rem;
  border-radius: 999px;
  background: var(--bg-surface);
  color: var(--text-muted);
  border: 1px solid var(--border-subtle);
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  transition: border-color 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.nav-pill:hover { border-color: var(--accent-es); color: var(--accent-es); transform: translateY(-1px); }

.hero {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-top: 4px solid var(--accent-es);
  border-radius: 16px;
  padding: 1.75rem 1.75rem 1.55rem;
  box-shadow: var(--shadow-card);
  margin-bottom: 1.45rem;
}
.hero-eyebrow {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--accent-es);
  margin: 0 0 0.45rem;
}
.hero h1 { margin: 0 0 0.5rem; font-size: 1.9rem; line-height: 1.18; letter-spacing: -0.02em; }
.hero p { margin: 0; color: var(--text-muted); max-width: 74ch; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 0.85rem;
  margin-top: 1.35rem;
}
.kpi-card {
  background: var(--surface-elevated);
  border: 1px solid var(--border-subtle);
  border-left: 3.5px solid var(--accent-es);
  border-radius: 12px;
  padding: 0.9rem 1rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.kpi-card.kpi-eu { border-left-color: var(--accent-eu); }
.kpi-card.kpi-rank { border-left-color: var(--accent-nace); }
.kpi-card.kpi-ine { border-left-color: var(--accent-es); }
.kpi-card.kpi-sepe { border-left-color: var(--accent-warn); }
.kpi-label {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-dim);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.kpi-value {
  font-size: 1.55rem;
  font-weight: 700;
  line-height: 1.2;
  margin: 0.3rem 0 0.25rem;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.015em;
}
.kpi-meta { font-size: 0.78rem; color: var(--text-muted); margin: 0; }

section.chapter {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 16px;
  padding: 1.5rem 1.6rem;
  margin-bottom: 1.35rem;
  box-shadow: var(--shadow-card);
}
.chapter-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.85rem;
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--border-subtle);
}
.chapter-header h2 { margin: 0; font-size: 1.28rem; letter-spacing: -0.015em; }
.badge {
  display: inline-block;
  font-size: 0.73rem;
  font-weight: 600;
  padding: 0.24rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--bg-subtle);
}
.badge-isco { color: var(--accent-es); border-color: var(--accent-es); background: var(--accent-es-soft); }
.badge-nace { color: var(--accent-nace); border-color: var(--accent-nace); background: var(--bg-subtle); }

.chart-card {
  background: var(--surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  padding: 1.05rem 1.15rem 1rem;
  margin: 0.95rem 0;
}
.chart-card-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.45rem;
}
.chart-card h3 { margin: 0; font-size: 1.02rem; font-weight: 700; color: var(--text-main); }
.meta-pills { display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center; }
.meta-pill {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.16rem 0.52rem;
  border-radius: 999px;
  background: var(--bg-surface);
  color: var(--text-muted);
  border: 1px solid var(--border-subtle);
  font-variant-numeric: tabular-nums;
}

.chart-note { font-size: 0.82rem; color: var(--text-muted); margin: 0.35rem 0 0.65rem; }
.cno-glossary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 0.75rem;
  margin: 0.85rem 0;
}
.cno-card {
  background: var(--surface-elevated);
  border: 1px solid var(--border-subtle);
  border-left: 3.5px solid var(--accent-es);
  border-radius: 10px;
  padding: 0.75rem 0.9rem;
}
.cno-card.cno-38 { border-left-color: var(--accent-eu); }
.cno-code {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  font-weight: 700;
  color: var(--accent-es);
  background: var(--accent-es-soft);
  padding: 0.14rem 0.48rem;
  border-radius: 999px;
  margin-bottom: 0.3rem;
}
.cno-card.cno-38 .cno-code {
  color: var(--accent-eu);
  background: var(--accent-eu-soft);
}
.cno-title { font-size: 0.88rem; font-weight: 700; color: var(--text-main); margin: 0 0 0.2rem; }
.cno-desc { font-size: 0.8rem; color: var(--text-muted); margin: 0; line-height: 1.45; }
.source-line {
  font-size: 0.79rem;
  color: var(--text-dim);
  margin: 0.75rem 0 0;
  padding-top: 0.6rem;
  border-top: 1px solid var(--border-subtle);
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
  margin: 0.55rem 0;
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
  gap: 1.05rem;
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 0.4rem;
}
.legend-swatch {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 0.35rem;
  vertical-align: middle;
}
.legend-hollow {
  background: var(--bg-surface);
  border: 2.5px solid var(--accent-es);
}
.legend-bar-swatch {
  display: inline-block;
  width: 14px;
  height: 10px;
  border-radius: 3px;
  margin-right: 0.35rem;
  vertical-align: middle;
}
.legend-bar-hatch {
  background: repeating-linear-gradient(
    -45deg,
    var(--accent-warn-soft),
    var(--accent-warn-soft) 3px,
    rgba(180, 83, 9, 0.35) 3px,
    rgba(180, 83, 9, 0.35) 5px
  );
  border: 1.5px solid var(--accent-warn);
}

.data-details {
  margin-top: 0.75rem;
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 0.5rem 0.8rem;
  background: var(--bg-surface);
}
.data-details summary {
  cursor: pointer;
  font-size: 0.83rem;
  font-weight: 600;
  color: var(--accent-es);
}
.data-details[open] summary { margin-bottom: 0.5rem; }

.table-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin-top: 0.75rem;
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
}
.data-details .table-wrap { margin-top: 0.35rem; }
table.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  margin: 0;
}
.wrap-cell { overflow-wrap: anywhere; word-break: break-word; }
table.data-table thead th {
  background: var(--bg-subtle);
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-dim);
  padding: 0.55rem 0.65rem;
  border-bottom: 1px solid var(--border-strong);
  text-align: left;
  white-space: nowrap;
}
table.data-table td {
  padding: 0.48rem 0.65rem;
  border-bottom: 1px solid var(--border-subtle);
  text-align: left;
}
table.data-table tbody tr:last-child td { border-bottom: 0; }
table.data-table tbody tr:hover { background: var(--surface-elevated); }
table.data-table th.num, table.data-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.data-table tr.row-es { background: var(--accent-es-soft); font-weight: 600; }
table.data-table tr.row-eu { background: var(--accent-eu-soft); font-weight: 600; }
.mono { font-family: var(--font-mono); font-size: 0.78rem; }

.status-pill {
  display: inline-block;
  font-size: 0.71rem;
  font-weight: 600;
  padding: 0.12rem 0.48rem;
  border-radius: 999px;
  white-space: nowrap;
}
.status-final { background: var(--accent-eu-soft); color: var(--accent-eu); }
.status-partial { background: var(--accent-warn-soft); color: var(--accent-warn); border: 1px solid var(--accent-warn); }
.status-missing { background: var(--bg-subtle); color: var(--text-dim); }

footer {
  max-width: 1080px;
  margin: 0 auto 2rem;
  padding: 0 1rem;
  font-size: 0.8rem;
  color: var(--text-dim);
  text-align: center;
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  * { transition: none !important; animation: none !important; }
}
@media print {
  .toolbar, .skip-link, .chapter-nav { display: none !important; }
  body { background: #fff; color: #000; }
  section.chapter, .hero, .chart-card { break-inside: avoid; box-shadow: none; border: 1px solid #94a3b8; }
}
"""
