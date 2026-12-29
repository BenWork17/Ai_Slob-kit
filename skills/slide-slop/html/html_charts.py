"""Small offline SVG charts for the HTML adapter; no browser dependencies."""

from __future__ import annotations

from html import escape
from math import fsum, isfinite
from typing import Any
from unicodedata import east_asian_width


def _safe(value: Any) -> str:
    return escape(str(value), quote=True)


def _cells(label: str) -> int:
    return sum(2 if east_asian_width(c) in "WF" else 1 for c in label)


def _format_value(value: int | float) -> str:
    shown = str(value)
    if isinstance(value, float) and len(shown) > 11:
        for precision in range(6, 0, -1):
            shown = format(value, f".{precision}g")
            if len(shown) <= 11:
                break
    return shown


def render_chart(chart: Any, kind: str) -> str:
    """Render a single series, or report why a chart cannot be shown truthfully."""
    def warn(message: str) -> str:
        return f'<p class="chart-warning">Không vẽ biểu đồ: {message}</p>'

    if chart is None or (isinstance(chart, dict) and not chart):
        return ""
    if not isinstance(chart, dict):
        return warn("dữ liệu biểu đồ không hợp lệ.")
    kind = {"bar": "vertical", "column": "vertical"}.get(kind, kind)
    if kind not in {"horizontal", "vertical", "line", "donut"}:
        return warn("loại biểu đồ chưa được hỗ trợ trong preview.")
    labels, values = chart.get("labels"), chart.get("values")
    if not isinstance(labels, list) or not isinstance(values, list) or not labels or len(labels) != len(values):
        return warn("số nhãn và số giá trị phải bằng nhau và khác 0.")
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        return warn("có nhãn bị trống hoặc sai kiểu.")
    if len(labels) > 8 or any(_cells(label) > (28 if kind in {"horizontal", "donut"} else 11) for label in labels):
        return warn("nhãn quá dày; hãy dùng bảng, cột ngang hoặc tách slide.")
    if kind == "line" and len(labels) < 2:
        return warn("đường xu hướng cần ít nhất hai kỳ.")
    if kind == "line" and chart.get("spacing", "equal") != "equal":
        return warn("đường xu hướng chỉ hỗ trợ các kỳ cách đều.")
    try:
        if any(type(value) not in (int, float) or not isfinite(value) for value in values):
            return warn("giá trị phải là số hữu hạn.")
    except OverflowError:
        return warn("giá trị vượt phạm vi biểu diễn.")
    display_values = chart.get("display_values")
    if (isinstance(display_values, list) and len(display_values) == len(values)
            and all(isinstance(label, str) and label.strip() for label in display_values)):
        shown = display_values
    else:
        shown = [_format_value(value) for value in values]
        if any(len(value) > 11 for value in shown):
            return warn("giá trị quá dài; hãy dùng bảng có đơn vị phù hợp.")
    scale = max(abs(v) for v in values) or 1
    scaled = [v / scale for v in values]
    low, high = min(0, *scaled), max(0, *scaled)
    if low == high:
        high = 1
    unit = _safe(chart.get("unit") or "Chưa khai báo đơn vị")
    alt = _safe(f"{chart.get('unit') or 'Chưa khai báo đơn vị'}. " + "; ".join(f"{label}: {value}" for label, value in zip(labels, shown)))
    out = [f'<svg class="native-chart chart-{kind}" viewBox="0 0 800 360" role="img" aria-label="{alt}" xmlns="http://www.w3.org/2000/svg">']

    def text(x: float, y: float, label: str, *, anchor: str = "start", css: str = "label") -> None:
        out.append(f'<text class="chart-{css}" x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}">{_safe(label)}</text>')

    def rule(x1: float, y1: float, x2: float, y2: float, css: str = "grid") -> None:
        out.append(f'<line class="chart-{css}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')

    def rect(x: float, y: float, w: float, h: float, category: int) -> None:
        out.append(f'<rect class="chart-mark chart-cat-{category}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"/>')

    if kind == "donut":
        if chart.get("parts_of_whole") is not True or not 2 <= len(values) <= 5 or any(v < 0 for v in values) or not any(values):
            return warn("vòng tỷ trọng cần 2–5 nhóm không chồng lặp, giá trị không âm và tổng dương.")
        total_ratio = fsum(scaled)
        total = total_ratio * scale
        if not isfinite(total):
            return warn("tổng vượt phạm vi biểu diễn.")
        text(203, 169, f"{total:.14g}", anchor="middle", css="total")
        text(203, 200, "Tổng", anchor="middle", css="axis")
        out.append('<circle class="chart-ring-track" cx="203" cy="166" r="110" fill="none" stroke-width="43"/>')
        offset = 0.0
        for i, (label, value, display) in enumerate(zip(labels, values, shown)):
            fraction = value * 100 / total
            if fraction:
                out.append(f'<circle class="chart-arc chart-cat-{i}" cx="203" cy="166" r="110" fill="none" stroke-width="43" pathLength="100" stroke-dasharray="{fraction:.9f} {100 - fraction:.9f}" stroke-dashoffset="{-offset:.9f}" transform="rotate(-90 203 166)"/>')
            offset += fraction
            row = 65 + i * 48
            out.append(f'<rect class="chart-mark chart-cat-{i}" x="414" y="{row - 13}" width="16" height="16" rx="3"/>')
            text(443, row, label)
            text(780, row, f"{display} / {fraction:.1f}%", anchor="end", css="value")
    elif kind == "horizontal":
        left, right, top, bottom = 223, 695, 22, 305

        def x(v: float) -> float:
            return left + (v - low) / (high - low) * (right - left)

        zero = x(0)
        slot = (bottom - top) / len(labels)
        h = min(34, slot * .57)
        for tick in sorted({low, high, 0.0, (low + high) / 2}):
            px = x(tick)
            rule(px, top, px, bottom, "zero" if tick == 0 else "grid")
            text(px, bottom + 25, f"{tick * scale:.4g}", anchor="middle", css="axis")
        for i, (label, value, display) in enumerate(zip(labels, scaled, shown)):
            cy = top + (i + .5) * slot
            end = x(value)
            text(left - 15, cy + 5, label, anchor="end")
            if value:
                rect(min(zero, end), cy - h / 2, abs(end - zero), h, i)
            text(786, cy + 5, display, anchor="end", css="value")
    else:
        left, right, top, bottom = 54, 746, 28, 292

        def y(v: float) -> float:
            return bottom - (v - low) / (high - low) * (bottom - top)

        ticks = {low, high, 0.0, (low + high) / 2}
        for tick in sorted(ticks):
            py = y(tick)
            rule(left, py, right, py, "zero" if tick == 0 else "grid")
            text(left - 10, py + 5, f"{tick * scale:.4g}", anchor="end", css="axis")
        slot = (right - left) / len(labels)
        pos = [(left + (i + .5) * slot, y(value)) for i, value in enumerate(scaled)]
        if kind == "line":
            points = " ".join(f"{px:.2f},{py:.2f}" for px, py in pos)
            out.append(f'<polyline class="chart-line" points="{points}" fill="none"/>')
        for i, ((px, py), label, value, display) in enumerate(zip(pos, labels, scaled, shown)):
            if kind == "line":
                out.append(f'<circle class="chart-mark" cx="{px:.2f}" cy="{py:.2f}" r="4.5"/>')
            elif value:
                width = min(53, slot * .48)
                rect(px - width / 2, min(py, y(0)), width, abs(py - y(0)), i)
            text(px, py - 10 if value >= 0 else py + 16, display, anchor="middle", css="value")
            text(px, bottom + 42, label, anchor="middle")
    out.append("</svg>")
    return f'<figure class="native-chart-wrap"><figcaption>{unit}</figcaption>{"".join(out)}</figure>'
