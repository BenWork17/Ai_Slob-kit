"""Secondary HTML preview + speaker_notes.md adapter (Owner: Nguyễn Văn Chương).

Renders a single self-contained offline 16:9 HTML file + clean speaker_notes.md
from slide_spec.json for active styles and the corporate branded profile.
Zero external CDN, zero CSS gradients, base64-embedded logos when brand is active.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import mimetypes
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from typing import Any

HTML_DIR = Path(__file__).resolve().parent
SKILL_DIR = HTML_DIR.parent
ROOT = SKILL_DIR.parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
LAYOUTS_DIR = SKILL_DIR / "layouts"
for _p in (str(HTML_DIR), str(SCRIPTS_DIR), str(LAYOUTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pptx_adapter as pa  # noqa: E402
import brand_logo_engine as ble  # noqa: E402
import formula_mapper as fm  # noqa: E402
from html_charts import render_chart  # noqa: E402
from slide_style import canvas_variables, chrome, presentation_tokens  # noqa: E402

TEMPLATE_PATH = HTML_DIR / "templates" / "preview_base.html"


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def _render_metric_cards(metrics: list[dict[str, Any]], accent_mode: str = "metric") -> str:
    if not metrics:
        return ""
    cards = []
    for m in metrics:
        if "value" in m and "label" in m and accent_mode == "kpi":
            delta = f'<div class="card-delta">{_esc(m.get("delta"))}</div>' if m.get("delta") else ""
            cards.append(
                f'<div class="card"><div class="card-val">{_esc(m["value"])}</div>'
                f'<div class="card-label">{_esc(m["label"])}</div>{delta}</div>'
            )
        else:
            cards.append(
                f'<div class="card"><div class="card-val">{_esc(m.get("value"))}</div>'
                f'<div class="card-label">{_esc(m.get("label"))}</div></div>'
            )
    return f'<div class="grid-cards">{"".join(cards)}</div>'


def _html_flow_palette(style: dict[str, Any], brand_ctx: dict[str, Any] | None, is_dark: bool) -> dict[str, str]:
    raw: dict[str, Any] = dict((style or {}).get("palette") or {})
    if brand_ctx and brand_ctx.get("palette"):
        raw.update(brand_ctx["palette"])
    if is_dark:
        return {
            "bg": str((raw.get("bg_dark") if brand_ctx else None) or raw.get("background") or "#0B0D10"),
            "fg": str((raw.get("text_on_dark") if brand_ctx else None) or raw.get("text") or "#FFFFFF"),
            "muted": str((raw.get("muted_on_dark") if brand_ctx else None) or raw.get("muted") or "#CBD5E1"),
            "accent": str((raw.get("accent_on_dark") if brand_ctx else None) or raw.get("accent") or "#38BDF8"),
            "surface": str(raw.get("surface_on_dark") or "#141821"),
            "border": str(raw.get("border_on_dark") or "#2A3140"),
            "alert": str(raw.get("alert") or "#FCA5A5"),
        }
    return {
        "bg": str(raw.get("background") or "#FFFFFF"),
        "fg": str(raw.get("text") or "#111827"),
        "muted": str(raw.get("muted") or "#5B6472"),
        "accent": str(raw.get("accent") or "#1A6EA6"),
        "surface": str(raw.get("surface") or "#F5F8FC"),
        "border": str(raw.get("border") or "#D8E2EC"),
        "alert": str(raw.get("alert") or "#B91C1C"),
    }


def _svg_wrap_lines(text: str, max_chars: int = 16, max_lines: int = 3) -> list[str]:
    words = str(text or "").split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) <= max_chars or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max(1, max_chars - 1)] + "…"
    return lines


def _render_flowchart_html(sl: dict[str, Any], pal: dict[str, str], uid: int = 0) -> str:
    from collections import deque

    fc = sl.get("flowchart") or {}
    nodes = [n for n in (fc.get("nodes") or []) if isinstance(n, dict) and n.get("id")]
    edges = [e for e in (fc.get("edges") or []) if isinstance(e, dict)]
    if not nodes:
        return ""

    W, H = 1000.0, 460.0
    pad_x, pad_y = 36.0, 28.0
    bx0, by0, bw, bh = pad_x, pad_y, W - 2 * pad_x, H - 2 * pad_y
    direction = str(fc.get("direction") or "LR").upper()
    horizontal = direction in {"LR", "RL"}
    mirror = direction in {"RL", "BT"}

    node_ids = [str(n["id"]) for n in nodes]
    node_by_id = {str(n["id"]): n for n in nodes}
    adj: dict[str, list[str]] = {nid: [] for nid in node_ids}
    for e in edges:
        s, t = str(e.get("source") or ""), str(e.get("target") or "")
        if s in adj and t in adj:
            adj[s].append(t)

    color = {nid: 0 for nid in node_ids}
    back_edges: set[tuple[str, str]] = set()

    def _dfs(u: str) -> None:
        color[u] = 1
        for v in adj.get(u, []):
            if color[v] == 1:
                back_edges.add((u, v))
            elif color[v] == 0:
                _dfs(v)
        color[u] = 2

    for nid in node_ids:
        if color[nid] == 0:
            _dfs(nid)

    dag_adj = {nid: [v for v in adj[nid] if (nid, v) not in back_edges] for nid in node_ids}
    dag_indeg = {nid: 0 for nid in node_ids}
    for _, vs in dag_adj.items():
        for v in vs:
            dag_indeg[v] += 1
    q = deque([nid for nid in node_ids if dag_indeg[nid] == 0])
    layer = {nid: 0 for nid in node_ids}
    while q:
        u = q.popleft()
        for v in dag_adj[u]:
            layer[v] = max(layer[v], layer[u] + 1)
            dag_indeg[v] -= 1
            if dag_indeg[v] == 0:
                q.append(v)
    lv_vals = sorted(set(layer.values()))
    lv_map = {lv: i for i, lv in enumerate(lv_vals)}
    layers: list[list[str]] = [[] for _ in lv_vals]
    for nid in node_ids:
        layers[lv_map[layer[nid]]].append(nid)

    n_layers = max(1, len(layers))

    def _size(n: dict[str, Any]) -> tuple[float, float]:
        sh = str(n.get("shape") or "rect")
        lbl = str(n.get("label") or n.get("id") or "")
        sw = max(95.0, min(210.0, 42.0 + len(lbl) * 8.2))
        shh = 64.0
        if sh == "diamond":
            sw, shh = max(140.0, min(220.0, 62.0 + len(lbl) * 9.5)), 88.0
        elif sh in {"circle", "double_circle"}:
            sw, shh = 104.0, 74.0
        elif sh == "hexagon":
            sw += 18.0
            shh = 72.0
        return sw, shh

    geom: dict[str, dict[str, Any]] = {}
    if horizontal:
        col_w = bw / n_layers
        for li, ly in enumerate(layers):
            m = max(1, len(ly))
            cx_col = bx0 + bw - (li + 0.5) * col_w if mirror else bx0 + (li + 0.5) * col_w
            for j, nid in enumerate(ly):
                n = node_by_id[nid]
                dw, dh = _size(n)
                nw = min(dw, max(70.0, col_w - 42.0))
                nh = min(dh, max(44.0, min(84.0, (bh / max(1, m + 1)) * 0.62 if m > 1 else 76.0)))
                cy = by0 + bh * (j + 1) / (m + 1)
                geom[nid] = {"cx": cx_col, "cy": cy, "w": nw, "h": nh, "node": n}
    else:
        row_h = bh / n_layers
        for li, ly in enumerate(layers):
            m = max(1, len(ly))
            cy_row = by0 + bh - (li + 0.5) * row_h if mirror else by0 + (li + 0.5) * row_h
            for j, nid in enumerate(ly):
                n = node_by_id[nid]
                dw, dh = _size(n)
                nw = min(dw, max(80.0, min(210.0, (bw / max(1, m + 1)) * 0.72 if m > 1 else 185.0)))
                nh = min(dh, max(44.0, row_h - 30.0))
                cx = bx0 + bw * (j + 1) / (m + 1)
                geom[nid] = {"cx": cx, "cy": cy_row, "w": nw, "h": nh, "node": n}

    def _boundary(gf: dict[str, Any], gt: dict[str, Any]) -> tuple[float, float]:
        cx1, cy1, w1, h1 = gf["cx"], gf["cy"], gf["w"], gf["h"]
        dx, dy = gt["cx"] - cx1, gt["cy"] - cy1
        sh = str(gf["node"].get("shape") or "rect")
        hw, hh = w1 / 2.0, h1 / 2.0
        if sh == "diamond":
            ux, uy = dx / hw, dy / hh
            denom = abs(ux) + abs(uy)
            s = 1.0 / denom if denom else 0.0
            return cx1 + ux * s * hw, cy1 + uy * s * hh
        if sh in {"circle", "double_circle"}:
            ux, uy = dx / hw, dy / hh
            d = math.hypot(ux, uy)
            s = 1.0 / d if d else 0.0
            return cx1 + ux * s * hw, cy1 + uy * s * hh
        sx = hw / abs(dx) if abs(dx) > 1e-6 else 1e9
        sy = hh / abs(dy) if abs(dy) > 1e-6 else 1e9
        s = min(sx, sy)
        return cx1 + dx * s, cy1 + dy * s

    marker_id = f"fc-arrow-{uid}"
    parts: list[str] = [
        f'<svg class="flowchart-svg" viewBox="0 0 {W:.0f} {H:.0f}" role="img" xmlns="http://www.w3.org/2000/svg">',
        f'<defs><marker id="{marker_id}" markerWidth="9" markerHeight="9" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L8,3 L0,6 Z" fill="{pal["accent"]}"/></marker></defs>',
    ]

    # Edges first
    for e in edges:
        s_id, t_id = str(e.get("source") or ""), str(e.get("target") or "")
        if s_id not in geom or t_id not in geom:
            continue
        gs, gt = geom[s_id], geom[t_id]
        x1, y1 = _boundary(gs, gt)
        x2, y2 = _boundary(gt, gs)
        style = str(e.get("style") or "solid")
        sw = "2.4" if style == "thick" else ("1.5" if style == "dotted" else "1.8")
        dash = ' stroke-dasharray="6 5"' if style == "dotted" else ""
        marker = ' marker-end="url(#' + marker_id + ')"' if e.get("arrow_end", True) else ""
        marker_start = ' marker-start="url(#' + marker_id + ')"' if e.get("arrow_start", False) else ""
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{pal["accent"]}" stroke-width="{sw}"{dash}{marker}{marker_start}/>'
        )
        lbl = str(e.get("label") or "").strip()
        if lbl:
            mx, my_e = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            lw = max(34.0, len(lbl) * 7.6 + 14.0)
            lh = 22.0
            parts.append(
                f'<rect x="{mx - lw / 2:.1f}" y="{my_e - lh / 2:.1f}" width="{lw:.1f}" height="{lh:.1f}" '
                f'rx="3" fill="{pal["bg"]}" stroke="{pal["border"]}" stroke-width="0.8"/>'
                f'<text x="{mx:.1f}" y="{my_e + 4:.1f}" text-anchor="middle" font-size="12" font-weight="700" '
                f'fill="{pal["fg"]}" font-family="Arial, sans-serif">{_esc(lbl)}</text>'
            )

    # Nodes
    for nid in node_ids:
        g = geom[nid]
        n = node_by_id[nid]
        sh = str(n.get("shape") or "rect")
        classes = {str(cl).lower() for cl in (n.get("classes") or [])}
        if classes & {"accent", "highlight", "primary", "start", "end", "terminator"} or sh == "stadium":
            fill, stroke, txt = pal["accent"], pal["accent"], "#FFFFFF" if pal["accent"].upper() != "#38BDF8" else "#0B0D10"
            if fill.upper() in {"#38BDF8", "#76B900", "#52B8F5", "#4CC2FF"}:
                txt = "#0B0D10"
        elif classes & {"warn", "alert", "danger"}:
            fill, stroke, txt = pal["surface"], pal["alert"], pal["fg"]
        elif sh == "diamond":
            fill, stroke, txt = pal["surface"], pal["accent"], pal["fg"]
        else:
            fill, stroke, txt = pal["surface"], pal["accent"], pal["fg"]

        cx, cy, nw, nh = g["cx"], g["cy"], g["w"], g["h"]
        rx, ry = nw / 2.0, nh / 2.0
        if sh == "diamond":
            pts = f"{cx:.1f},{cy - ry:.1f} {cx + rx:.1f},{cy:.1f} {cx:.1f},{cy + ry:.1f} {cx - rx:.1f},{cy:.1f}"
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        elif sh == "hexagon":
            k = rx * 0.35
            pts = f"{cx - rx + k:.1f},{cy - ry:.1f} {cx + rx - k:.1f},{cy - ry:.1f} {cx + rx:.1f},{cy:.1f} {cx + rx - k:.1f},{cy + ry:.1f} {cx - rx + k:.1f},{cy + ry:.1f} {cx - rx:.1f},{cy:.1f}"
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        elif sh in {"circle", "double_circle"}:
            parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
            if sh == "double_circle":
                parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx * 0.78:.1f}" ry="{ry * 0.78:.1f}" fill="none" stroke="{stroke}" stroke-width="1.2"/>')
        elif sh == "cylinder":
            parts.append(f'<rect x="{cx - rx:.1f}" y="{cy - ry:.1f}" width="{nw:.1f}" height="{nh:.1f}" rx="{rx * 0.45:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        elif sh == "parallelogram":
            k = rx * 0.28
            pts = f"{cx - rx + k:.1f},{cy - ry:.1f} {cx + rx:.1f},{cy - ry:.1f} {cx + rx - k:.1f},{cy + ry:.1f} {cx - rx:.1f},{cy + ry:.1f}"
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        elif sh == "trapezoid":
            k = rx * 0.30
            pts = f"{cx - rx + k:.1f},{cy - ry:.1f} {cx + rx - k:.1f},{cy - ry:.1f} {cx + rx:.1f},{cy + ry:.1f} {cx - rx:.1f},{cy + ry:.1f}"
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        else:
            rad = 18.0 if sh in {"round", "stadium"} else 2.0
            parts.append(f'<rect x="{cx - rx:.1f}" y="{cy - ry:.1f}" width="{nw:.1f}" height="{nh:.1f}" rx="{rad}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
            if sh == "subroutine":
                parts.append(f'<line x1="{cx - rx + 8:.1f}" y1="{cy - ry:.1f}" x2="{cx - rx + 8:.1f}" y2="{cy + ry:.1f}" stroke="{stroke}" stroke-width="1.2"/>')
                parts.append(f'<line x1="{cx + rx - 8:.1f}" y1="{cy - ry:.1f}" x2="{cx + rx - 8:.1f}" y2="{cy + ry:.1f}" stroke="{stroke}" stroke-width="1.2"/>')

        label = str(n.get("label") or nid)
        max_chars = max(8, int(nw / 8.5))
        lines = _svg_wrap_lines(label, max_chars=max_chars, max_lines=3)
        fs = 14 if len(lines) <= 1 else (12.5 if len(lines) == 2 else 11)
        line_h = fs + 3
        start_y = cy - (len(lines) - 1) * line_h / 2.0 + fs * 0.34
        spans = "".join(
            f'<tspan x="{cx:.1f}" dy="{0 if i == 0 else line_h:.1f}">{_esc(line)}</tspan>'
            for i, line in enumerate(lines)
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{start_y:.1f}" text-anchor="middle" font-size="{fs}" '
            f'font-weight="700" fill="{txt}" font-family="Arial, sans-serif">{spans}</text>'
        )

    parts.append("</svg>")
    return '<div class="flowchart-wrap">' + "".join(parts) + "</div>"


def _chart_with_unit(sl: dict[str, Any]) -> Any:
    chart = sl.get("chart")
    if isinstance(chart, dict) and chart and not chart.get("unit") and sl.get("unit"):
        return {**chart, "unit": sl["unit"]}
    return chart


def _render_diagram_html(
    sl: dict[str, Any],
    layout: str,
    style: dict[str, Any] | None = None,
    brand_ctx: dict[str, Any] | None = None,
    is_dark: bool = False,
) -> str:
    """Render grounded diagram layouts as self-contained HTML (0 gradients, 0 external refs)."""
    if layout == "diagram_table":
        return ""
    if layout == "diagram_flowchart":
        if not sl.get("flowchart"):
            return ""
        pal = _html_flow_palette(style or {}, brand_ctx, is_dark)
        return _render_flowchart_html(sl, pal, uid=int(sl.get("index") or 0))
    chart_kinds = {
        "diagram_horizontal_bar": "horizontal",
        "diagram_vertical_bar": "vertical",
        "diagram_line_chart": "line",
        "diagram_donut_chart": "donut",
    }
    if layout in chart_kinds:
        chart_html = render_chart(_chart_with_unit(sl), chart_kinds[layout])
        metrics = list(sl.get("metrics") or [])
        if layout == "diagram_horizontal_bar" and metrics and chart_html.startswith("<figure"):
            summary = "".join(
                f'<div class="kpi-mini"><div class="val">{_esc(m.get("value", ""))}</div>'
                f'<div class="lbl">{_esc(m.get("label"))}</div>'
                + (f'<div class="dlt">{_esc(m["delta"])}</div>' if m.get("delta") else "")
                + "</div>"
                for m in metrics[:4]
            )
            omitted = len(metrics) - 4
            notice = (
                f'<p class="chart-warning" role="note">Chỉ hiển thị 4/{len(metrics)} chỉ số; '
                f'{omitted} chỉ số còn lại không hiển thị trong preview.</p>'
                if omitted > 0 else ""
            )
            return f'<div class="diagram-split">{chart_html}<div><div class="kpi-mini-grid">{summary}</div>{notice}</div></div>'
        return chart_html

    if layout == "diagram_timeline":
        ms = [m for m in (sl.get("milestones") or [])[:6] if isinstance(m, dict)]
        if not ms:
            return ""
        parts = []
        for i, m in enumerate(ms):
            if i > 0:
                parts.append('<div class="tl-arrow">→</div>')
            parts.append(
                f'<div class="tl-card"><div class="tl-year">{_esc(m.get("year"))}</div>'
                f'<div class="tl-name">{_esc(m.get("name"))}</div>'
                f'<div class="tl-detail">{_esc(m.get("detail") or "")}</div></div>'
            )
        return f'<div class="timeline-strip">{"".join(parts)}</div>'

    if layout == "diagram_pipeline":
        stages = [s for s in (sl.get("stages") or sl.get("steps") or [])[:5] if isinstance(s, dict)]
        if not stages:
            return ""
        cards = []
        for i, st in enumerate(stages):
            if i > 0:
                cards.append('<div class="pipe-arrow">→</div>')
            num = str(st.get("step") or f"{i + 1:02d}")
            if num.isdigit():
                num = num.zfill(2)
            cards.append(
                f'<div class="step-card"><div class="step-num">{_esc(num)}</div>'
                f'<div class="step-name">{_esc(st.get("name"))}</div>'
                f'<div class="step-detail">{_esc(st.get("detail") or "")}</div></div>'
            )
        out = f'<div class="pipeline-strip">{"".join(cards)}</div>'
        labels = [str(p) for p in (sl.get("pipeline") or []) if str(p).strip() not in {"→", "->", "-"}]
        if labels:
            out += f'<div class="callout-line">{_esc(" → ".join(labels))}</div>'
        return out

    if layout == "diagram_funnel":
        tiers = [t for t in (sl.get("funnel") or sl.get("tiers") or [])[:5] if isinstance(t, dict)]
        if not tiers:
            return ""
        colors = ["#111827", "#0B4F78", "#09406B", "#0E3558", "#132B42"]
        widths_map = {2: [100, 74], 3: [100, 78, 56], 4: [100, 84, 68, 52], 5: [100, 88, 76, 64, 52]}
        widths = widths_map.get(len(tiers), [100] * len(tiers))
        t_html = []
        for i, t in enumerate(tiers):
            val = str(t.get("value") or "")
            unit = str(t.get("unit") or "")
            if unit and unit not in val:
                val = f"{val} {unit}".strip()
            t_html.append(
                f'<div class="funnel-tier" style="width:{widths[i]}%;background:{colors[i % len(colors)]};">'
                f'<div><div class="tier-name">{_esc(t.get("name"))}</div>'
                f'<div class="tier-detail">{_esc(t.get("detail") or "")}</div></div>'
                f'<div class="tier-val">{_esc(val)}</div></div>'
            )
        return f'<div class="funnel-stack">{"".join(t_html)}</div>'

    if layout == "diagram_matrix":
        quads = list(sl.get("quadrants") or [])[:4]
        if not quads:
            return ""
        q_html = []
        for q in quads:
            if not isinstance(q, dict):
                continue
            hi = " highlight" if q.get("highlight") else ""
            pl = q.get("players") or ""
            if isinstance(pl, list):
                pl = " · ".join(str(x) for x in pl)
            q_html.append(
                f'<div class="quad{hi}"><div class="quad-name">{_esc(q.get("name"))}</div>'
                f'<div class="quad-players">{_esc(pl)}</div></div>'
            )
        grid = (
            f'<div><div class="matrix-grid" style="width:100%;">{"".join(q_html)}</div>'
            f'<div class="axis-row" style="width:100%;"><span>{_esc(sl.get("x_low") or "")}</span>'
            f'<span>{_esc(sl.get("x_high") or "")}</span></div></div>'
        )
        return (
            f'<div class="matrix-wrap"><div class="matrix-ycol"><span>{_esc(sl.get("y_high") or "")}</span>'
            f'<span>{_esc(sl.get("y_low") or "")}</span></div>{grid}</div>'
        )

    if layout == "diagram_flywheel":
        raw_nodes = sl.get("flywheel_nodes") or []
        nodes: list[str] = []
        for n in raw_nodes[:5]:
            lbl = str(n.get("label") or n.get("name") or "") if isinstance(n, dict) else str(n or "")
            if lbl.strip():
                nodes.append(lbl.strip())
        if not nodes:
            return ""
        center = str(sl.get("flywheel_center") or "")
        paras = [str(p) for p in (sl.get("paragraphs") or sl.get("bullets") or [])[:4]]
        n = len(nodes)
        pos_html = []
        for i, lbl in enumerate(nodes):
            ang = -math.pi / 2.0 + i * 2.0 * math.pi / n
            left = 50.0 + 40.0 * math.cos(ang)
            top = 50.0 + 40.0 * math.sin(ang)
            pos_html.append(f'<div class="fw-node" style="left:{left:.1f}%;top:{top:.1f}%;">{_esc(lbl)}</div>')
        ring = f'<div class="flywheel-ring"><div class="fw-center">{_esc(center)}</div>{"".join(pos_html)}</div>'
        if paras:
            p_html = "".join(
                f'<p style="font-size:clamp(11px,1.05vw,14px);line-height:1.4;margin-bottom:8px;">{_esc(p)}</p>'
                for p in paras
            )
            return f'<div class="flywheel-split"><div>{p_html}</div><div>{ring}</div></div>'
        return ring

    if layout == "diagram_pillars":
        pillars = list(sl.get("pillars") or [])[:5]
        if not pillars:
            return ""
        cards = []
        for i, p in enumerate(pillars):
            nm = p.get("name") if isinstance(p, dict) else str(p)
            dt = p.get("detail") if isinstance(p, dict) else ""
            tags = p.get("tags") if isinstance(p, dict) else ""
            cards.append(
                f'<div class="pillar-card"><div class="pillar-num">{i + 1:02d}</div>'
                f'<div class="pillar-name">{_esc(nm)}</div>'
                f'<div class="pillar-detail">{_esc(dt or "")}</div>'
                + (f'<div class="pillar-tags">{_esc(tags)}</div>' if tags else "")
                + "</div>"
            )
        return f'<div class="pillars-strip">{"".join(cards)}</div>'

    return ""


def _resolve_asset_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.exists():
        return p
    if not p.is_absolute():
        alt = ROOT / p
        if alt.exists():
            return alt
    return p


def _math_block_html(sl: dict[str, Any], idx: int) -> str:
    path_str = str(sl.get("math_png_path") or "").strip()
    if not path_str:
        if sl.get("math_latex"):
            return (
                f'<div class="math-missing" role="note">'
                f'[Chưa render được ảnh công thức (slide {idx}, math_png_path).]</div>'
            )
        return ""
    p = _resolve_asset_path(path_str)
    if not p.exists() or not p.is_file():
        return (
            f'<div class="math-missing" role="note">'
            f'[Thiếu ảnh công thức (slide {idx}, math_png_path): {_esc(path_str)}]</div>'
        )
    try:
        raw = p.read_bytes()
        if not raw:
            raise ValueError("empty image")
        b64 = base64.b64encode(raw).decode("ascii")
        mime = mimetypes.guess_type(str(p))[0] or "image/png"
        return f'<div class="math-block"><img class="math-img" src="data:{mime};base64,{b64}" alt="Equation"></div>'
    except Exception:
        return (
            f'<div class="math-missing" role="note">'
            f'[Không đọc được ảnh công thức (slide {idx}, math_png_path).]</div>'
        )


def _slide_math_color(
    sl: dict[str, Any],
    style: dict[str, Any],
    corporate_mode: bool,
    brand_ctx: dict[str, Any] | None,
) -> str:
    layout = str(sl.get("layout") or "bullets")
    surface_mode = (brand_ctx.get("surface_mode") if (corporate_mode and brand_ctx) else "auto") or "auto"
    if corporate_mode and surface_mode == "light":
        is_dark = False
    elif corporate_mode and surface_mode == "dark":
        is_dark = True
    elif corporate_mode and surface_mode == "mixed":
        is_dark = layout in {"corp_cover", "corp_closing_cta", "ndr_cover", "ndr_closing"}
    else:
        surface = str(sl.get("surface") or ("dark" if layout in {"corp_cover", "corp_closing_cta"} else "light"))
        is_dark = (surface == "dark") if corporate_mode else (layout in {"cover", "cta"})
        if not corporate_mode and layout not in {"cover", "statement", "hero_metric", "pillars", "metric_compare", "cta"}:
            pal_style = style.get("palette") or {}
            if str(pal_style.get("background", "#FFFFFF")).upper() == "#FFFFFF":
                is_dark = False
    return _html_flow_palette(style, brand_ctx, is_dark)["fg"]


def _academic_formula(sl: dict[str, Any], color: str) -> str:
    def embedded(path: Path) -> str:
        if path.is_file() and path.stat().st_size <= 8 * 1024 * 1024:
            data = path.read_bytes()
            if data.startswith(b"\x89PNG\r\n\x1a\n"):
                uri = base64.b64encode(data).decode("ascii")
                return f'<img class="formula-image" src="data:image/png;base64,{uri}" alt="Công thức">'
        return ""

    supplied = sl.get("math_png_path")
    if supplied:
        try:
            picture = embedded(Path(supplied))
            if picture:
                return picture
        except OSError:
            pass
    if sl.get("math_latex"):
        from render_math_png import MathRenderError, render_math_png

        try:
            work = ROOT / ".anti-slop"
            work.mkdir(exist_ok=True)
            with TemporaryDirectory(prefix="html-formula-", dir=work) as scratch:
                path = Path(scratch) / "formula.png"
                render_math_png(sl["math_latex"], path, color=color)
                picture = embedded(path)
                if picture:
                    return picture
        except (MathRenderError, OSError):
            pass
    return '<p class="chart-warning">Không thể hiển thị công thức từ dữ liệu nguồn.</p>'


def _render_slide_inner(
    sl: dict[str, Any],
    idx: int,
    total: int,
    spec: dict[str, Any],
    style: dict[str, Any],
    corporate_mode: bool,
    brand_ctx: dict[str, Any] | None,
) -> tuple[str, bool]:
    layout = str(sl.get("layout") or "bullets")
    rules = chrome(style, layout, corporate=corporate_mode)
    surface_mode = (brand_ctx.get("surface_mode") if brand_ctx else "auto") or "auto"
    if corporate_mode:
        if surface_mode == "mixed":
            is_dark = layout in {"corp_cover", "corp_closing_cta", "ndr_cover", "ndr_closing"}
        elif surface_mode in {"light", "dark"}:
            is_dark = surface_mode == "dark"
        else:
            is_dark = (sl.get("surface") or ("dark" if layout in {"corp_cover", "corp_closing_cta"} else "light")) == "dark"
    else:
        # Plain decks use their YAML palette on every layout, including cover/closing.
        bg = (spec.get("brand") or {}).get("palette", {}).get("background", "#FFFFFF")
        try:
            rgb = tuple(int(bg[i:i+2], 16) for i in (1, 3, 5))
            is_dark = sum(c * weight for c, weight in zip(rgb, (.299, .587, .114))) < 90
        except (TypeError, ValueError):
            is_dark = False

    title = str(sl.get("title") or "")
    subtitle = str(sl.get("subtitle") or "")
    section = str(sl.get("section") or "")
    bullets = [str(b) for b in (sl.get("bullets") or [])]
    citation = str(sl.get("source_citation") or "")
    meta = spec.get("meta") or {}

    # Logo embedding (base64 data URI) for corporate brand
    logo_img_html = ""
    if corporate_mode and brand_ctx:
        bg_hex = brand_ctx["palette"]["bg_dark"] if is_dark else brand_ctx["palette"]["background"]
        logo_path, _ = ble.choose_logo_variant(brand_ctx, bg_hex)
        data_uri = ble.logo_to_data_uri(logo_path)
        if data_uri:
            ctx = _esc(brand_ctx.get("alt_text") or "Company logo")
            logo_img_html = f'<img class="brand-logo" src="{data_uri}" alt="{ctx}">'

    # Build body HTML by layout family
    body_parts: list[str] = []
    if layout.startswith("diagram_"):
        frag = _render_diagram_html(sl, layout, style=style, brand_ctx=brand_ctx, is_dark=is_dark)
        if frag:
            body_parts.append(frag)
    elif layout in {"corp_problem_solution"}:
        lt = _esc(sl.get("left_title") or "Problem / Vấn đề")
        rt = _esc(sl.get("right_title") or "Solution / Giải pháp")
        li = sl.get("left_bullets") or bullets
        ri = sl.get("right_bullets") or sl.get("solution_bullets") or []
        lhtml = "".join(f"<li>{_esc(x)}</li>" for x in li)
        rhtml = "".join(f"<li>{_esc(x)}</li>" for x in ri)
        body_parts.append(
            f'<div class="two-col">'
            f'<div class="problem-card"><h3>{lt}</h3><ul class="bullets">{lhtml}</ul></div>'
            f'<div class="solution-card"><h3>{rt}</h3><ul class="bullets">{rhtml}</ul></div>'
            f'</div>'
        )
    elif layout in {"corp_market_funnel"}:
        tiers = list(sl.get("funnel") or sl.get("tiers") or sl.get("stages") or [])[:3]
        colors = ["var(--bg-dark)", "var(--accent)", "#0B4F78"]
        widths = ["98%", "78%", "58%"]
        tier_html = []
        for i, t in enumerate(tiers):
            tier_html.append(
                f'<div class="funnel-tier" style="width:{widths[min(i, 2)]};background:{colors[min(i, 2)]};">'
                f'<div><div class="tier-name">{_esc(t.get("name"))}</div>'
                f'<div class="tier-detail">{_esc(t.get("detail") or t.get("note") or "")}</div></div>'
                f'<div class="tier-val">{_esc(t.get("value"))}</div></div>'
            )
        body_parts.append(f'<div class="funnel-stack">{"".join(tier_html)}</div>')
        if sl.get("callout"):
            body_parts.append(f'<div class="callout-line">{_esc(sl["callout"])}</div>')
    elif layout in {"corp_architecture"}:
        stages = list(sl.get("stages") or sl.get("steps") or [])[:4]
        step_html = []
        for i, st in enumerate(stages):
            num = str(st.get("step") or f"{i + 1:02d}")
            num = num.zfill(2) if num.isdigit() else num
            step_html.append(
                f'<div class="step-card"><div class="step-num">{_esc(num)}</div>'
                f'<div class="step-name">{_esc(st.get("name"))}</div>'
                f'<div class="step-detail">{_esc(st.get("detail"))}</div></div>'
            )
        body_parts.append(f'<div class="pipeline">{"".join(step_html)}</div>')
    elif layout in {"corp_matrix"}:
        quads = list(sl.get("quadrants") or [])[:4]
        q_html = []
        for q in quads:
            hi = " highlight" if q.get("highlight") else ""
            players = q.get("players") or ""
            if isinstance(players, list):
                players = " · ".join(str(x) for x in players)
            q_html.append(
                f'<div class="quad{hi}"><div class="quad-name">{_esc(q.get("name"))}</div>'
                f'<div class="quad-players">{_esc(players)}</div></div>'
            )
        body_parts.append(f'<div class="matrix-grid">{"".join(q_html)}</div>')
        body_parts.append(
            f'<div class="axis-row"><span>{_esc(sl.get("x_low") or "Affordable")}</span>'
            f'<span>{_esc(sl.get("x_high") or "Expensive")}</span></div>'
        )
    elif layout in {"hero_metric"}:
        hm = sl.get("hero_metric") or {}
        val = _esc(hm.get("value") or "")
        lbl = _esc(hm.get("label") or (bullets[0] if bullets else ""))
        body_parts.append(
            f'<div class="hero-metric-value">{val}</div>'
            f'<div class="hero-metric-label">{lbl}</div>'
        )
    elif layout in {"pillars"} and bullets:
        cards = []
        for i, b in enumerate(bullets[:3]):
            cards.append(
                f'<div class="card"><div class="card-num">0{i + 1}</div>'
                f'<div class="card-label">{_esc(b)}</div></div>'
            )
        body_parts.append(f'<div class="grid-cards">{"".join(cards)}</div>')
    else:
        metrics = list(sl.get("metrics") or [])
        if metrics:
            body_parts.append(_render_metric_cards(metrics, accent_mode="kpi" if corporate_mode else "metric"))
        elif subtitle:
            body_parts.append(f'<div class="subtitle">{_esc(subtitle)}</div>')
        if bullets and layout not in {"metric_compare"}:
            bhtml = "".join(f"<li>{_esc(b)}</li>" for b in bullets)
            body_parts.append(f'<ul class="bullets">{bhtml}</ul>')
        elif bullets and layout == "metric_compare" and not metrics:
            bhtml = "".join(f"<li>{_esc(b)}</li>" for b in bullets)
            body_parts.append(f'<ul class="bullets">{bhtml}</ul>')

    if sl.get("table") and sl["table"].get("headers") and sl["table"].get("rows"):
        th = "".join(f"<th>{_esc(h)}</th>" for h in sl["table"]["headers"])
        trs = "".join(
            "<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in row) + "</tr>"
            for row in sl["table"]["rows"]
        )
        body_parts.append(f'<div class="table-wrap"><table class="ppt-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

    if not layout.startswith("diagram_") and sl.get("chart") is not None:
        chart = _chart_with_unit(sl)
        kind = (chart.get("type") or "vertical") if isinstance(chart, dict) else "vertical"
        if not isinstance(kind, str):
            kind = "unsupported"
        fragment = render_chart(chart, kind)
        if fragment:
            body_parts.append(fragment)

    if sl.get("callout") and layout not in {"corp_market_funnel"}:
        body_parts.append(f'<div class="callout-line">{_esc(sl["callout"])}</div>')

    if style.get("layout_preference") == "two_column_math_intuition" and (sl.get("math_latex") or sl.get("math_png_path")):
        # The academic pack puts the supplied formula at left and intuition at right.
        formula = _academic_formula(sl, _html_flow_palette(style, brand_ctx, is_dark)["fg"])
        body_parts = ([f'<div class="math-intuition"><div>{formula}</div><div>{"".join(body_parts)}</div></div>']
                      if body_parts else [formula])
    else:
        math_html = _math_block_html(sl, int(sl.get("index", idx)))
        if math_html:
            body_parts.insert(0, math_html)

    # Headings / top row
    show_top_divider = corporate_mode and layout not in {"corp_cover", "corp_closing_cta"}
    top_html = (
        f'<div class="slide-top">'
        f'{logo_img_html}'
        f'<div class="slide-headings">'
        f'{"<div class=kicker>" + _esc(section) + "</div>" if section and rules["section"] else ""}'
        f'<h2 class="slide-title">{_esc(title)}</h2>'
        f'</div></div>'
    )
    if show_top_divider:
        top_html += '<div class="divider"></div>'

    # Keep explicit source information even if the chosen slide design hides it.
    date = str(meta.get("date_stamp") or "") if corporate_mode or style.get("require_date_stamp") else ""
    confidential = str(meta.get("confidential_label") or "")
    footer_left = "  |  ".join(p for p in [citation, date] if p) if rules["citation"] else ""
    footer_right = "  ·  ".join(p for p in [confidential, f"{sl.get('index', idx)} / {total}" if rules["page_number"] else ""] if p) if rules["footer"] else ""
    footer_html = (f'<div class="slide-footer"><span>{_esc(footer_left)}</span><span>{_esc(footer_right)}</span></div>'
                   if footer_left or footer_right else "")
    outside = [section] if section and not rules["section"] else []
    if not rules["citation"]:
        outside.extend(p for p in [citation, date] if p)
    if confidential and not rules["footer"]:
        outside.append(confidential)
    context_html = ('<details class="source-context" open><summary>Ngữ cảnh và nguồn</summary>'
                    + ''.join(f'<p>{_esc(p)}</p>' for p in outside) + '</details>') if outside else ""
    flags = (" no-left-strip" if not rules["left_strip"] else "") + (" no-top-strip" if not rules["top_strip"] else "")
    accent_html = '<div class="slide-accent-bar"></div>' if rules["left_strip"] else ""
    notes_text = _esc(sl.get("speaker_notes") or "")

    slide_html = (
        f'<section class="slide-wrap{" theme-dark" if is_dark else ""}{" branded" if corporate_mode else ""}{flags}" '
        f'data-slide="{sl.get("index", idx)}">\n'
        f'  <div class="slide">\n'
        f'    {accent_html}\n'
        f'    {top_html}\n'
        f'    <div class="slide-body">{"".join(body_parts)}</div>\n'
        f'    {footer_html}\n'
        f'  </div>\n'
        f'  {context_html}\n'
        f'  <div class="notes-box">{notes_text}</div>\n'
        f'</section>'
    )
    return slide_html, is_dark


def _render_html_with_math(
    raw_spec: dict[str, Any],
    out_html_path: str | Path | None = None,
    math_out_dir: str | Path | None = None,
) -> tuple[str, list[dict[str, Any]], list[str]]:
    style = pa.load_style(raw_spec.get("style_id") or "standard-clean")[0]
    spec, _warnings = pa.resolve_defaults(raw_spec, style)
    brand = spec.get("brand") or {}
    corporate_mode = bool(
        brand.get("corporate_theme")
        or brand.get("brand_kit_path")
        or brand.get("logo_variants")
        or any(str(s.get("layout") or "").startswith("corp_") for s in spec.get("slides") or [])
    )
    brand_ctx = ble.resolve_corporate_brand(spec, style) if corporate_mode else None

    slide_colors: dict[int, str] = {}
    for idx, sl in enumerate(spec.get("slides") or [], start=1):
        if isinstance(sl, dict):
            slide_colors[int(sl.get("index") or idx)] = _slide_math_color(sl, style, corporate_mode, brand_ctx)
    math_res = fm.map_slide_spec_math(
        spec,
        out_dir=math_out_dir,
        render=True,
        detect_inline=True,
        slide_colors=slide_colors,
    )
    spec = math_res["spec"]
    math_assets = math_res["math_assets"]
    math_warnings = math_res["warnings"]

    pal = brand_ctx["palette"] if brand_ctx else brand["palette"]
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    # The PPTX adapter supplies generation defaults; conversion must not invent a source date.
    if not (raw_spec.get("meta") or {}).get("date_stamp"):
        spec["meta"]["date_stamp"] = ""
    slides = spec.get("slides") or []
    total = len(slides)
    slide_blocks: list[str] = []
    for idx, sl in enumerate(slides, start=1):
        block, _dark = _render_slide_inner(sl, idx, total, spec, style, corporate_mode, brand_ctx)
        slide_blocks.append(block)

    meta = spec.get("meta") or {}
    doc_title = str(meta.get("title") or f"Slide Preview — {spec.get('style_id')}")
    lang = str(spec.get("language") or "vi")
    if lang not in {"vi", "en", "ja"}:
        lang = "vi"
    tokens = presentation_tokens(style, brand_ctx["font_family"] if brand_ctx else brand.get("font_family"))
    canvas = canvas_variables(*pa.ASPECT_RATIOS[spec["aspect_ratio"]])
    plain = not corporate_mode
    doc_meta = f"{spec.get('style_id')} · {total} slides · {spec.get('aspect_ratio')}"
    if brand_ctx and brand_ctx.get("company_name"):
        doc_meta = f"{brand_ctx['company_name']} · {doc_meta}"

    replacements = {
        "{{LANG}}": _esc(lang),
        "{{DOC_TITLE}}": _esc(doc_title),
        "{{DOC_META}}": _esc(doc_meta),
        "{{BG}}": pal.get("background", "#FFFFFF"),
        "{{FG}}": pal.get("text", "#222222"),
        "{{ACCENT}}": pal.get("accent", "#1D6FA5"),
        "{{MUTED}}": pal.get("muted", "#6B7280"),
        "{{SURFACE}}": pal.get("surface", "#F8FAFC"),
        "{{BORDER}}": pal.get("border", "#E2E8F0"),
        "{{ALERT}}": pal.get("alert", "#B91C1C"),
        "{{ACCENT_SOFT}}": pal.get("accent_soft", "#EFF6FF"),
        "{{BG_DARK}}": pal.get("background") if plain else pal.get("bg_dark", "#111827"),
        "{{TEXT_ON_DARK}}": pal.get("text") if plain else pal.get("text_on_dark", "#FFFFFF"),
        "{{MUTED_ON_DARK}}": pal.get("muted") if plain else pal.get("muted_on_dark", "#CBD5E1"),
        "{{ACCENT_ON_DARK}}": pal.get("accent") if plain else pal.get("accent_on_dark", "#38BDF8"),
        "{{SURFACE_ON_DARK}}": pal.get("surface_on_dark", "#1F2937"),
        "{{FONT_FAMILY}}": tokens["font"],
        "{{STYLE_ID}}": _esc(style["style_id"]),
        "{{STYLE_VARIABLES}}": tokens["variables"],
        "{{CANVAS_VARIABLES}}": canvas,
        "{{DECK_MODE}}": "plain-deck" if plain else "corporate-deck",
        "{{SLIDES_HTML}}": "\n".join(slide_blocks),
    }
    rendered = template
    for k, v in replacements.items():
        rendered = rendered.replace(k, v)

    if out_html_path:
        target = Path(out_html_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8")
    return rendered, math_assets, math_warnings


def render_html(
    raw_spec: dict[str, Any],
    out_html_path: str | Path | None = None,
    math_out_dir: str | Path | None = None,
) -> str:
    rendered, _assets, _warns = _render_html_with_math(raw_spec, out_html_path, math_out_dir=math_out_dir)
    return rendered


def render_speaker_notes_md(raw_spec: dict[str, Any]) -> str:
    style = pa.load_style(raw_spec.get("style_id") or "standard-clean")[0]
    spec, _ = pa.resolve_defaults(raw_spec, style)
    meta = spec.get("meta") or {}
    slides = spec.get("slides") or []
    brand = spec.get("brand") or {}
    lines = [
        f"# Speaker Notes — {meta.get('title') or 'Presentation'}",
        "",
        f"- **Style:** `{spec.get('style_id')}`",
        f"- **Slides:** {len(slides)}",
        f"- **Language:** `{spec.get('language')}`",
    ]
    if brand.get("company_name"):
        lines.append(f"- **Company / Brand:** {brand['company_name']}")
    lines.append("")

    for idx, sl in enumerate(slides, start=1):
        section = f" — {sl['section']}" if sl.get("section") else ""
        lines.append(f"## Slide {sl.get('index', idx)}{section}: {sl.get('title') or ''}")
        lines.append("")
        lines.append(f"- **Layout:** `{sl.get('layout')}` | **Title Kind:** `{sl.get('title_kind')}`")
        if sl.get("source_citation"):
            lines.append(f"- **Citation:** {sl['source_citation']}")
        notes = (sl.get("speaker_notes") or "").strip()
        if notes:
            lines.append(f"- **Notes:** {notes}")
        else:
            bullets = sl.get("bullets") or []
            if bullets:
                lines.append(f"- **Talking Points:** " + " | ".join(str(b) for b in bullets))
            else:
                lines.append("- **Notes:** (No speaker notes provided)")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_preview(
    raw_spec: dict[str, Any],
    out_html: str | Path | None = None,
    out_notes: str | Path | None = None,
    math_out_dir: str | Path | None = None,
) -> dict[str, Any]:
    html_content, math_assets, math_warnings = _render_html_with_math(raw_spec, out_html, math_out_dir=math_out_dir)
    notes_md = render_speaker_notes_md(raw_spec)
    if out_notes:
        notes_path = Path(out_notes)
        notes_path.parent.mkdir(parents=True, exist_ok=True)
        notes_path.write_text(notes_md, encoding="utf-8")
    return {
        "status": "SAVED",
        "out_html": str(out_html) if out_html else None,
        "out_notes": str(out_notes) if out_notes else None,
        "html_bytes": len(html_content.encode("utf-8")),
        "notes_bytes": len(notes_md.encode("utf-8")),
        "style_id": raw_spec.get("style_id"),
        "slide_count": len(raw_spec.get("slides") or []),
        "math_assets": math_assets,
        "math_warnings": math_warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Render self-contained offline HTML preview + speaker_notes.md from slide_spec.json")
    parser.add_argument("--spec", required=True, help="Path to slide_spec JSON file")
    parser.add_argument("--out-html", default="", help="Output .html path")
    parser.add_argument("--out-notes", default="", help="Output speaker_notes.md path")
    parser.add_argument("--math-out-dir", default="", help="Optional output dir for rendered formula PNGs (default: .anti-slop/math)")
    args = parser.parse_args()

    raw_spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    res = build_preview(
        raw_spec,
        out_html=args.out_html or None,
        out_notes=args.out_notes or None,
        math_out_dir=args.math_out_dir or None,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
