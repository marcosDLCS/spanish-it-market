"""Tufte-inspired native inline SVG charts (zero external JS libraries) with WCAG labels."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from html import escape

from src.curation.metrics import (
    Eu27RankingResult,
    MonthlyEvolutionSummary,
    SepeAnnualSnapshotSummary,
)
from src.domain.models import TimeSeriesPoint
from src.domain.sources import PeriodStatus

_SAFE_ID_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def _safe_svg_id(raw: str) -> str:
    cleaned = _SAFE_ID_RE.sub("-", raw).strip("-").lower()
    return cleaned or "series"


def _nice_bounds(values: Sequence[float]) -> tuple[float, float]:
    """Compute readable y-axis bounds with calm editorial padding."""
    if not values:
        return 0.0, 10.0
    lo = min(values)
    hi = max(values)
    if lo == hi:
        pad = max(abs(lo) * 0.15, 1.0)
        return max(0.0, lo - pad), hi + pad
    span = hi - lo
    return max(0.0, lo - span * 0.2), hi + span * 0.2


def _format_compact_tick(val: float) -> str:
    """Format large axis ticks compactly (e.g. 40k, 240k) for clean SVG margins."""
    abs_val = abs(val)
    if abs_val >= 1000:
        if abs_val >= 10000:
            return f"{val / 1000:.0f}k"
        return f"{val / 1000:.1f}k"
    return f"{val:,.0f}"


def _partial_hatch_defs(pat_id: str) -> str:
    """Return an SVG diagonal ink-hatch pattern for partial/incomplete bars."""
    return (
        f'<pattern id="{pat_id}" width="7" height="7" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)">'
        '<rect width="7" height="7" fill="var(--accent-warn-soft)"/>'
        '<line x1="0" y1="0" x2="0" y2="7" stroke="var(--accent-warn)" '
        'stroke-width="2.1" stroke-opacity="0.5"/>'
        "</pattern>"
    )


def _area_gradient_defs(grad_id: str, color_var: str) -> str:
    """Return a subtle translucent area tint under editorial line curves."""
    return (
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{color_var}" stop-opacity="0.16"/>'
        f'<stop offset="100%" stop-color="{color_var}" stop-opacity="0.01"/>'
        "</linearGradient>"
    )


def _line_series_svg(
    points: Sequence[TimeSeriesPoint],
    *,
    color: str,
    x_for_idx: dict[str, float],
    y_for_val: Callable[[float], float],
    baseline_y: float | None = None,
    area_grad_id: str | None = None,
    stroke_width: float = 2.4,
) -> tuple[
    str,
    tuple[float, float, float, PeriodStatus, str] | None,
    tuple[float, float, float, PeriodStatus, str] | None,
]:
    """Render connected SVG path(s), optional area fill, and accessible point markers."""
    segments: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    markers: list[str] = []
    first_valid: tuple[float, float, float, PeriodStatus, str] | None = None
    last_valid: tuple[float, float, float, PeriodStatus, str] | None = None

    for pt in points:
        if pt.period not in x_for_idx or pt.value is None:
            if current:
                segments.append(current)
                current = []
            continue
        x = x_for_idx[pt.period]
        y = float(y_for_val(pt.value))
        current.append((x, y))
        entry = (x, y, pt.value, pt.status, pt.period)
        if first_valid is None:
            first_valid = entry
        last_valid = entry
        is_partial = pt.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE)
        fill = "var(--bg-surface)" if is_partial else color
        stroke = color if is_partial else "var(--bg-surface)"
        stroke_w = "2.2" if is_partial else "1.8"
        radius = "4.6" if is_partial else "3.8"
        flag_note = f" ({pt.status.value})" if is_partial else ""
        tip = escape(f"{pt.period}: {pt.value:.2f}{flag_note}")
        markers.append(
            f'<circle class="chart-point" tabindex="0" role="img" '
            f'aria-label="{tip}" data-tooltip="{tip}" '
            f'cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{stroke_w}"><title>{tip}</title></circle>'
        )
    if current:
        segments.append(current)

    areas: list[str] = []
    if area_grad_id and baseline_y is not None:
        for seg in segments:
            if len(seg) < 2:
                continue
            line_d = " ".join(
                f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(seg)
            )
            area_d = (
                f"{line_d} L{seg[-1][0]:.1f},{baseline_y:.1f} L{seg[0][0]:.1f},{baseline_y:.1f} Z"
            )
            areas.append(f'<path d="{area_d}" fill="url(#{area_grad_id})"/>')

    paths = [
        '<path d="'
        + " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(seg))
        + f'" fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        for seg in segments
        if len(seg) >= 2
    ]
    return "".join(areas) + "".join(paths) + "".join(markers), first_valid, last_valid


def render_spain_vs_eu27_line_svg(
    es_points: Sequence[TimeSeriesPoint],
    eu_points: Sequence[TimeSeriesPoint],
    *,
    title: str,
    desc: str,
    unit_suffix: str = "%",
) -> str:
    """Render Tufte-style dual inline SVG line chart with direct end-of-line labels."""
    periods = sorted({p.period for p in (*es_points, *eu_points)})
    if not periods:
        return ""
    numeric_vals = [float(p.value) for p in (*es_points, *eu_points) if p.value is not None]
    if not numeric_vals:
        return ""

    w, h = 760, 265
    pad_l, pad_r, pad_t, pad_b = 50, 96, 24, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    baseline_y = pad_t + plot_h
    y_min, y_max = _nice_bounds(numeric_vals)

    def y_for_val(val: float) -> float:
        return pad_t + plot_h - ((val - y_min) / (y_max - y_min)) * plot_h

    step_x = plot_w / max(len(periods) - 1, 1)
    x_map = {
        period: (pad_l + plot_w / 2 if len(periods) == 1 else pad_l + idx * step_x)
        for idx, period in enumerate(periods)
    }

    grid_parts: list[str] = []
    for tick_idx in range(5):
        frac = tick_idx / 4.0
        val = y_min + frac * (y_max - y_min)
        y = y_for_val(val)
        stroke = "var(--border-strong)" if tick_idx == 0 else "var(--grid-line)"
        grid_parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{stroke}"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="10.5" '
            f'fill="var(--text-dim)">{val:.1f}{escape(unit_suffix)}</text>'
        )

    x_labels = [
        f'<text x="{x_map[p]:.1f}" y="{h - 12}" text-anchor="middle" font-size="10.5" '
        f'fill="var(--text-dim)">{escape(p)}</text>'
        for p in periods
    ]

    area_id = f"grad-area-{_safe_svg_id(title)}"
    eu_svg, _, eu_last = _line_series_svg(
        sorted(eu_points, key=lambda p: p.period),
        color="var(--accent-eu)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
        stroke_width=2.2,
    )
    es_svg, _, es_last = _line_series_svg(
        sorted(es_points, key=lambda p: p.period),
        color="var(--accent-es)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
        baseline_y=baseline_y,
        area_grad_id=area_id,
        stroke_width=2.8,
    )

    # Direct right-edge end-of-line labels with vertical de-collision.
    end_labels: list[tuple[float, float, str, str]] = []
    if es_last is not None:
        lx, ly, lv, lstatus, _ = es_last
        star = "*" if lstatus in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        end_labels.append((ly, lx, f"ES {lv:.1f}{unit_suffix}{star}", "var(--accent-es)"))
    if eu_last is not None:
        lx, ly, lv, lstatus, _ = eu_last
        star = "*" if lstatus in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        end_labels.append((ly, lx, f"EU-27 {lv:.1f}{unit_suffix}{star}", "var(--accent-eu)"))

    end_labels.sort(key=lambda item: item[0])
    min_gap = 15.0
    placed_y: list[float] = []
    labels_svg = ""
    for raw_y, lx, text, color in end_labels:
        ty = raw_y
        if placed_y and ty - placed_y[-1] < min_gap:
            ty = placed_y[-1] + min_gap
        ty = max(pad_t + 6, min(baseline_y - 2, ty))
        placed_y.append(ty)
        labels_svg += (
            f'<text x="{lx + 9:.1f}" y="{ty + 4:.1f}" font-size="11" font-weight="700" '
            f'fill="{color}">{escape(text)}</text>'
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        f"<defs>{_area_gradient_defs(area_id, 'var(--accent-es)')}</defs>"
        + "".join(grid_parts)
        + "".join(x_labels)
        + eu_svg
        + es_svg
        + labels_svg
        + "</svg>"
    )


def render_peer_comparison_bar_svg(
    ranking: Eu27RankingResult,
    *,
    title: str,
    desc: str,
    unit_suffix: str = "%",
) -> str:
    """Render sharp architectural horizontal bars with EU-27 reference rule."""
    rows = [r for r in ranking.benchmarks if r.value is not None]
    if not rows:
        return ""
    rows_sorted = sorted(rows, key=lambda r: -(r.value or 0.0))
    max_val = max(float(r.value or 0.0) for r in rows_sorted)
    if max_val <= 0:
        max_val = 1.0

    row_h = 28
    pad_t, pad_b, pad_l, pad_r = 26, 14, 96, 96
    w = 760
    h = pad_t + pad_b + len(rows_sorted) * row_h
    bar_max_w = w - pad_l - pad_r

    parts: list[str] = []
    eu_row = next((r for r in rows_sorted if r.geo == "EU27_2020"), None)
    if eu_row is not None and eu_row.value is not None:
        eu_x = pad_l + (float(eu_row.value) / max_val) * bar_max_w
        parts.append(
            f'<line x1="{eu_x:.1f}" y1="{pad_t - 6}" x2="{eu_x:.1f}" y2="{h - pad_b + 2}" '
            'stroke="var(--accent-eu)" stroke-width="1.2" stroke-opacity="0.55"/>'
            f'<text x="{eu_x:.1f}" y="{pad_t - 11}" text-anchor="middle" font-size="9.5" '
            'font-weight="700" letter-spacing="0.06em" fill="var(--accent-eu)">EU-27 AVG</text>'
        )

    for idx, row in enumerate(rows_sorted):
        y = pad_t + idx * row_h
        val = float(row.value or 0.0)
        bar_w = (val / max_val) * bar_max_w
        if row.geo == "ES":
            color = "var(--accent-es)"
        elif row.geo == "EU27_2020":
            color = "var(--accent-eu)"
        else:
            color = "var(--bar-peer)"
        is_key = row.geo in ("ES", "EU27_2020")
        rank_suffix = f" · #{row.rank}" if row.rank is not None else ""
        flag = "*" if row.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        tip = escape(f"{row.geo}: {val:.1f}{unit_suffix}{flag}{rank_suffix}")
        parts.append(
            f'<text x="{pad_l - 10}" y="{y + 16}" text-anchor="end" font-size="11" '
            f'font-weight="{"700" if is_key else "500"}" '
            f'fill="var(--text-main)">{escape(row.geo)}</text>'
            f'<rect x="{pad_l}" y="{y + 4}" width="{bar_max_w:.1f}" height="16" rx="2" '
            'fill="var(--bg-subtle)"/>'
            f'<rect class="chart-point" tabindex="0" role="img" '
            f'aria-label="{tip}" data-tooltip="{tip}" '
            f'x="{pad_l}" y="{y + 4}" width="{bar_w:.1f}" height="16" rx="2" '
            f'fill="{color}"><title>{tip}</title></rect>'
            f'<text x="{pad_l + bar_w + 8:.1f}" y="{y + 16}" font-size="11" '
            f'font-weight="{"700" if is_key else "500"}" fill="var(--text-main)">'
            f"{val:.1f}{escape(unit_suffix)}{flag}{escape(rank_suffix)}</text>"
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>" + "".join(parts) + "</svg>"
    )


def render_ine_quarterly_line_svg(
    points: Sequence[TimeSeriesPoint],
    *,
    title: str,
    desc: str,
    unit_suffix: str = "k",
) -> str:
    """Render 5-year quarterly INE EPA line chart with direct first & last callouts."""
    ordered = sorted(points, key=lambda p: (p.year, p.subperiod or 0))
    vals = [float(p.value) for p in ordered if p.value is not None]
    if not ordered or not vals:
        return ""

    w, h = 760, 250
    pad_l, pad_r, pad_t, pad_b = 58, 42, 26, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    baseline_y = pad_t + plot_h
    y_min, y_max = _nice_bounds(vals)

    def y_for_val(val: float) -> float:
        return pad_t + plot_h - ((val - y_min) / (y_max - y_min)) * plot_h

    periods = [p.period for p in ordered]
    step_x = plot_w / max(len(periods) - 1, 1)
    x_map = {
        period: (pad_l + plot_w / 2 if len(periods) == 1 else pad_l + idx * step_x)
        for idx, period in enumerate(periods)
    }

    grid: list[str] = []
    for tick_idx in range(5):
        val = y_min + (tick_idx / 4.0) * (y_max - y_min)
        y = y_for_val(val)
        stroke = "var(--border-strong)" if tick_idx == 0 else "var(--grid-line)"
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{stroke}"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="10.5" '
            f'fill="var(--text-dim)">{val:.0f}{escape(unit_suffix)}</text>'
        )

    label_step = max(1, len(periods) // 8)
    x_labels = [
        f'<text x="{x_map[p]:.1f}" y="{h - 12}" text-anchor="middle" font-size="10" '
        f'fill="var(--text-dim)">{escape(p)}</text>'
        for idx, p in enumerate(periods)
        if idx % label_step == 0 or idx == len(periods) - 1
    ]

    area_id = f"grad-area-ine-{_safe_svg_id(title)}"
    line_svg, first_pt, last_pt = _line_series_svg(
        ordered,
        color="var(--accent-es)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
        baseline_y=baseline_y,
        area_grad_id=area_id,
        stroke_width=2.6,
    )

    callouts = ""
    if first_pt is not None and last_pt is not None and first_pt[4] != last_pt[4]:
        fx, fy, fv, fstatus, _ = first_pt
        fstar = "*" if fstatus in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        callouts += (
            f'<text x="{fx:.1f}" y="{max(14.0, fy - 10):.1f}" text-anchor="start" '
            f'font-size="10.5" font-weight="600" fill="var(--text-dim)">'
            f"{fv:.1f}{escape(unit_suffix)}{fstar}</text>"
        )
    if last_pt is not None:
        lx, ly, lv, lstatus, _ = last_pt
        lstar = "*" if lstatus in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        callouts += (
            f'<text x="{lx:.1f}" y="{max(14.0, ly - 10):.1f}" text-anchor="end" '
            f'font-size="11.5" font-weight="700" fill="var(--accent-es)">'
            f"{lv:.1f}{escape(unit_suffix)}{lstar}</text>"
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        f"<defs>{_area_gradient_defs(area_id, 'var(--accent-es)')}</defs>"
        + "".join(grid)
        + "".join(x_labels)
        + line_svg
        + callouts
        + "</svg>"
    )


def render_sepe_monthly_svg(
    summary: MonthlyEvolutionSummary,
    *,
    title: str,
    desc: str,
    accent_var: str = "var(--accent-es)",
) -> str:
    """Render SEPE monthly architectural columns with diagonal ink-hatch partial bars."""
    pts = [p for p in summary.points if p.value is not None]
    if not pts:
        return ""
    max_val = max(float(p.value or 0.0) for p in pts)
    if max_val <= 0:
        max_val = 1.0

    pat_id = f"pat-inc-monthly-{_safe_svg_id(summary.indicator_id)}"
    w, h = 760, 232
    pad_l, pad_r, pad_t, pad_b = 54, 22, 28, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    slot_w = plot_w / len(pts)
    bar_w = min(56.0, max(6.0, slot_w * 0.6))

    parts: list[str] = []
    for tick_idx in range(5):
        val = (tick_idx / 4.0) * max_val
        y = pad_t + plot_h - (val / max_val) * plot_h
        stroke = "var(--border-strong)" if tick_idx == 0 else "var(--grid-line)"
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{stroke}"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="10" '
            f'fill="var(--text-dim)">{_format_compact_tick(val)}</text>'
        )

    show_val_labels = len(pts) <= 12
    label_step = max(1, len(pts) // 8)
    for idx, pt in enumerate(pts):
        val = float(pt.value or 0.0)
        bh = max(2.0, (val / max_val) * plot_h)
        x = pad_l + idx * slot_w + (slot_w - bar_w) / 2
        y = pad_t + plot_h - bh
        is_inc = pt.status in (PeriodStatus.INCOMPLETE, PeriodStatus.PROVISIONAL)
        fill = f"url(#{pat_id})" if is_inc else accent_var
        stroke = ' stroke="var(--accent-warn)" stroke-width="1.5"' if is_inc else ""
        suffix = "*" if is_inc else ""
        tip = escape(f"{pt.period}: {val:,.0f}{' (incomplete)' if is_inc else ''}")
        parts.append(
            f'<rect class="chart-point" tabindex="0" role="img" '
            f'aria-label="{tip}" data-tooltip="{tip}" '
            f'x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="2" '
            f'fill="{fill}"{stroke}><title>{tip}</title></rect>'
        )
        if show_val_labels:
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{max(14.0, y - 6):.1f}" text-anchor="middle" '
                f'font-size="10.5" font-weight="700" fill="var(--text-main)">'
                f"{val:,.0f}{suffix}</text>"
            )
        if idx % label_step == 0 or idx == len(pts) - 1:
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{h - 12}" text-anchor="middle" '
                f'font-size="10" fill="var(--text-dim)">{escape(pt.period)}{suffix}</text>'
            )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        f"<defs>{_partial_hatch_defs(pat_id)}</defs>" + "".join(parts) + "</svg>"
    )


def render_sepe_annual_bar_svg(
    summary: SepeAnnualSnapshotSummary,
    *,
    title: str,
    desc: str,
    accent_var: str = "var(--accent-es)",
) -> str:
    """Render 5-year SEPE CNO-11 ICT architectural columns with hatched YTD bar."""
    pts = [p for p in summary.points if p.value is not None]
    if not pts:
        return ""
    max_val = max(float(p.value or 0.0) for p in pts)
    if max_val <= 0:
        max_val = 1.0

    pat_id = f"pat-inc-annual-{_safe_svg_id(summary.indicator_id)}"
    w, h = 760, 242
    pad_l, pad_r, pad_t, pad_b = 54, 24, 30, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    slot_w = plot_w / len(pts)
    bar_w = min(74.0, slot_w * 0.52)

    parts: list[str] = []
    for tick_idx in range(5):
        val = (tick_idx / 4.0) * max_val
        y = pad_t + plot_h - (val / max_val) * plot_h
        stroke = "var(--border-strong)" if tick_idx == 0 else "var(--grid-line)"
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{stroke}"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="10" '
            f'fill="var(--text-dim)">{_format_compact_tick(val)}</text>'
        )

    for idx, pt in enumerate(pts):
        val = float(pt.value or 0.0)
        bh = max(2.0, (val / max_val) * plot_h)
        x = pad_l + idx * slot_w + (slot_w - bar_w) / 2
        y = pad_t + plot_h - bh
        is_inc = pt.status in (PeriodStatus.INCOMPLETE, PeriodStatus.PROVISIONAL)
        fill = f"url(#{pat_id})" if is_inc else accent_var
        stroke = ' stroke="var(--accent-warn)" stroke-width="1.5"' if is_inc else ""
        suffix = "*" if is_inc else ""
        tip = escape(f"{pt.period}: {val:,.0f}{' (incomplete)' if is_inc else ''}")
        parts.append(
            f'<rect class="chart-point" tabindex="0" role="img" '
            f'aria-label="{tip}" data-tooltip="{tip}" '
            f'x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="2" '
            f'fill="{fill}"{stroke}><title>{tip}</title></rect>'
            f'<text x="{x + bar_w / 2:.1f}" y="{max(14.0, y - 7):.1f}" text-anchor="middle" '
            f'font-size="11.5" font-weight="700" fill="var(--text-main)">'
            f"{val:,.0f}{suffix}</text>"
            f'<text x="{x + bar_w / 2:.1f}" y="{h - 12}" text-anchor="middle" '
            f'font-size="10.5" fill="var(--text-dim)">{escape(pt.period)}{suffix}</text>'
        )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        f"<defs>{_partial_hatch_defs(pat_id)}</defs>" + "".join(parts) + "</svg>"
    )
