"""Pure native inline SVG charts (zero external JS libraries) with WCAG labels."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from src.curation.metrics import Eu27RankingResult, MonthlyEvolutionSummary
from src.domain.models import TimeSeriesPoint
from src.domain.sources import PeriodStatus


def _nice_bounds(values: Sequence[float]) -> tuple[float, float]:
    """Compute readable y-axis bounds with padding."""
    if not values:
        return 0.0, 10.0
    lo = min(values)
    hi = max(values)
    if lo == hi:
        pad = max(abs(lo) * 0.15, 1.0)
        return max(0.0, lo - pad), hi + pad
    span = hi - lo
    return max(0.0, lo - span * 0.15), hi + span * 0.15


def _line_series_svg(
    points: Sequence[TimeSeriesPoint],
    *,
    color: str,
    x_for_idx: dict[str, float],
    y_for_val: callable | object,
) -> str:
    """Render connected SVG path segments (breaking on None) plus solid/hollow markers."""
    assert callable(y_for_val)
    segments: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    markers: list[str] = []

    for pt in points:
        if pt.period not in x_for_idx or pt.value is None:
            if current:
                segments.append(current)
                current = []
            continue
        x = x_for_idx[pt.period]
        y = float(y_for_val(pt.value))
        current.append((x, y))
        is_partial = pt.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE)
        fill = "var(--bg-surface)" if is_partial else color
        stroke_w = "2.5" if is_partial else "1.5"
        flag_note = f" ({pt.status.value})" if is_partial else ""
        markers.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{fill}" stroke="{color}" '
            f'stroke-width="{stroke_w}"><title>{escape(pt.period)}: {pt.value:.2f}'
            f"{escape(flag_note)}</title></circle>"
        )
    if current:
        segments.append(current)

    paths = [
        '<path d="'
        + " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(seg))
        + f'" fill="none" stroke="{color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        for seg in segments
        if len(seg) >= 2
    ]
    return "".join(paths) + "".join(markers)


def render_spain_vs_eu27_line_svg(
    es_points: Sequence[TimeSeriesPoint],
    eu_points: Sequence[TimeSeriesPoint],
    *,
    title: str,
    desc: str,
    unit_suffix: str = "%",
) -> str:
    """Render dual inline SVG line chart comparing Spain vs. EU-27 over 5 years."""
    periods = sorted({p.period for p in (*es_points, *eu_points)})
    if not periods:
        return ""
    numeric_vals = [float(p.value) for p in (*es_points, *eu_points) if p.value is not None]
    if not numeric_vals:
        return ""

    w, h = 760, 260
    pad_l, pad_r, pad_t, pad_b = 56, 28, 22, 42
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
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
        grid_parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            'stroke="var(--border-subtle)" stroke-dasharray="3,3"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" '
            f'fill="var(--text-dim)">{val:.1f}{escape(unit_suffix)}</text>'
        )

    x_labels = [
        f'<text x="{x_map[p]:.1f}" y="{h - 14}" text-anchor="middle" font-size="11" '
        f'fill="var(--text-dim)">{escape(p)}</text>'
        for p in periods
    ]

    es_svg = _line_series_svg(
        sorted(es_points, key=lambda p: p.period),
        color="var(--accent-es)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
    )
    eu_svg = _line_series_svg(
        sorted(eu_points, key=lambda p: p.period),
        color="var(--accent-eu)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
    )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        + "".join(grid_parts)
        + "".join(x_labels)
        + eu_svg
        + es_svg
        + "</svg>"
    )


def render_peer_comparison_bar_svg(
    ranking: Eu27RankingResult,
    *,
    title: str,
    desc: str,
    unit_suffix: str = "%",
) -> str:
    """Render horizontal bar chart for ES, EU-27 aggregate, and curated peers."""
    rows = [r for r in ranking.benchmarks if r.value is not None]
    if not rows:
        return ""
    rows_sorted = sorted(rows, key=lambda r: -(r.value or 0.0))
    max_val = max(float(r.value or 0.0) for r in rows_sorted)
    if max_val <= 0:
        max_val = 1.0

    row_h = 28
    pad_t, pad_b, pad_l, pad_r = 16, 16, 94, 84
    w = 760
    h = pad_t + pad_b + len(rows_sorted) * row_h
    bar_max_w = w - pad_l - pad_r

    parts: list[str] = []
    for idx, row in enumerate(rows_sorted):
        y = pad_t + idx * row_h
        val = float(row.value or 0.0)
        bar_w = (val / max_val) * bar_max_w
        if row.geo == "ES":
            color = "var(--accent-es)"
        elif row.geo == "EU27_2020":
            color = "var(--accent-eu)"
        else:
            color = "var(--text-dim)"
        rank_suffix = f" (#{row.rank})" if row.rank is not None else ""
        flag = "*" if row.status in (PeriodStatus.PROVISIONAL, PeriodStatus.INCOMPLETE) else ""
        parts.append(
            f'<text x="{pad_l - 8}" y="{y + 17}" text-anchor="end" font-size="12" '
            f'font-weight="{"700" if row.geo in ("ES", "EU27_2020") else "500"}" '
            f'fill="var(--text-main)">{escape(row.geo)}</text>'
            f'<rect x="{pad_l}" y="{y + 5}" width="{bar_w:.1f}" height="16" rx="4" fill="{color}"/>'
            f'<text x="{pad_l + bar_w + 8:.1f}" y="{y + 17}" font-size="11.5" '
            f'fill="var(--text-main)">{val:.1f}{escape(unit_suffix)}{flag}{escape(rank_suffix)}</text>'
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
    """Render 5-year quarterly INE EPA Section J inline SVG line chart."""
    ordered = sorted(points, key=lambda p: (p.year, p.subperiod or 0))
    vals = [float(p.value) for p in ordered if p.value is not None]
    if not ordered or not vals:
        return ""

    w, h = 760, 240
    pad_l, pad_r, pad_t, pad_b = 62, 24, 20, 44
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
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
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            'stroke="var(--border-subtle)" stroke-dasharray="3,3"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" '
            f'fill="var(--text-dim)">{val:.0f}{escape(unit_suffix)}</text>'
        )

    label_step = max(1, len(periods) // 8)
    x_labels = [
        f'<text x="{x_map[p]:.1f}" y="{h - 14}" text-anchor="middle" font-size="10.5" '
        f'fill="var(--text-dim)">{escape(p)}</text>'
        for idx, p in enumerate(periods)
        if idx % label_step == 0 or idx == len(periods) - 1
    ]

    line_svg = _line_series_svg(
        ordered,
        color="var(--accent-nace)",
        x_for_idx=x_map,
        y_for_val=y_for_val,
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
        + "".join(grid)
        + "".join(x_labels)
        + line_svg
        + "</svg>"
    )


def render_sepe_monthly_svg(
    summary: MonthlyEvolutionSummary,
    *,
    title: str,
    desc: str,
) -> str:
    """Render SEPE monthly series as an inline SVG bar chart flagging incomplete years."""
    pts = [p for p in summary.points if p.value is not None]
    if not pts:
        return ""
    max_val = max(float(p.value or 0.0) for p in pts)
    if max_val <= 0:
        max_val = 1.0

    w, h = 760, 220
    pad_l, pad_r, pad_t, pad_b = 58, 20, 18, 42
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    slot_w = plot_w / len(pts)
    bar_w = max(3.0, slot_w * 0.72)

    bars: list[str] = []
    label_step = max(1, len(pts) // 8)
    for idx, pt in enumerate(pts):
        val = float(pt.value or 0.0)
        bh = (val / max_val) * plot_h
        x = pad_l + idx * slot_w + (slot_w - bar_w) / 2
        y = pad_t + plot_h - bh
        is_inc = pt.status in (PeriodStatus.INCOMPLETE, PeriodStatus.PROVISIONAL)
        fill = "var(--bg-surface)" if is_inc else "var(--accent-es)"
        stroke = (
            ' stroke="var(--accent-warn)" stroke-width="1.8" stroke-dasharray="3,2"'
            if is_inc
            else ""
        )
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'fill="{fill}"{stroke}><title>{escape(pt.period)}: {val:.0f}'
            f"{' (incomplete)' if is_inc else ''}</title></rect>"
        )
        if idx % label_step == 0 or idx == len(pts) - 1:
            bars.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{h - 14}" text-anchor="middle" '
                f'font-size="10" fill="var(--text-dim)">{escape(pt.period)}</text>'
            )

    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>" + "".join(bars) + "</svg>"
    )
