"""Primary PPTX adapter (Ticket S1-07 · Owner: Nguyễn Đình Huy / Nguyễn Bá Nam).

Design principle: ZERO-CRASH DEFAULTS.
Any missing optional input (template_pptx, logo_path, palette, font, meta, footer,
aspect_ratio, layout, citation, etc.) automatically resolves to a clean, safe default
and records a warning instead of crashing.

Usage:
    # Inspect resolved defaults without requiring python-pptx:
    python skills/slide-slop/scripts/pptx_adapter.py --spec sample.json --dry-run

    # Render editable .pptx (requires: pip install python-pptx pyyaml):
    python skills/slide-slop/scripts/pptx_adapter.py --spec sample.json --out .anti-slop/output.pptx
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = Path(__file__).resolve().parents[1]
STYLES_DIR = SKILL_DIR / "styles"
LAYOUTS_DIR = SKILL_DIR / "layouts"

ASPECT_RATIOS: dict[str, tuple[float, float]] = {
    "16:9": (13.333, 7.5),
    "4:3": (10.0, 7.5),
}

DEFAULT_PALETTE: dict[str, str] = {
    "background": "#FFFFFF",
    "text": "#171A1F",
    "accent": "#0E5A54",
    "muted": "#6C7480",
    "surface": "#F6F4EE",
    "border": "#DDD8CC",
}

SAFE_FONTS: dict[str, str] = {
    "vi": "Arial",
    "en": "Arial",
    "ja": "Yu Gothic",
    "multi": "Noto Sans",
}

DEFAULT_LAYOUT_MAX_CHARS: dict[str, int] = {
    "cover": 120,
    "bullets": 420,
    "two_col": 480,
    "table": 600,
    "metric_chart": 300,
    "chart": 260,
    "appendix": 700,
    "closing": 140,
}

MARGIN_X_IN = 0.65
HEADER_TOP_IN = 0.35
FOOTER_HEIGHT_IN = 0.40


# ---------------------------------------------------------------------------
# 1. Defaults & style loading (pure Python — works without python-pptx)
# ---------------------------------------------------------------------------

def load_style(style_id: str) -> tuple[dict[str, Any], list[str]]:
    warnings: list[str] = []
    path = STYLES_DIR / f"{style_id}.yaml"
    if not path.exists():
        fallback_path = STYLES_DIR / "standard-clean.yaml"
        warnings.append(f"style '{style_id}' not found -> fallback to 'standard-clean'")
        if not fallback_path.exists():
            return {"style_id": "standard-clean", "palette": DEFAULT_PALETTE.copy()}, warnings
        path = fallback_path
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data, warnings


def resolve_defaults(spec: dict[str, Any], style: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[str]]:
    """Fill every missing field with a safe default. Never mutates caller's dict."""
    s = copy.deepcopy(spec)
    warnings: list[str] = []

    if not s.get("style_id"):
        s["style_id"] = "standard-clean"
        warnings.append("missing style_id -> default 'standard-clean'")

    if style is None:
        style, style_warns = load_style(s["style_id"])
        warnings.extend(style_warns)

    if s.get("aspect_ratio") not in ASPECT_RATIOS:
        if s.get("aspect_ratio"):
            warnings.append(f"unsupported aspect_ratio '{s['aspect_ratio']}' -> default '16:9'")
        s["aspect_ratio"] = "16:9"

    lang = s.get("language") or "vi"
    if lang not in SAFE_FONTS:
        warnings.append(f"unsupported language '{lang}' -> default 'vi'")
        lang = "vi"
    s["language"] = lang

    s.setdefault("output_path", ".anti-slop/output.pptx")

    # Meta defaults
    meta = dict(s.get("meta") or {})
    first_title = (s.get("slides") or [{}])[0].get("title") or "Untitled Presentation"
    meta.setdefault("title", first_title)
    meta.setdefault("subtitle", "")
    meta.setdefault("presenter", "")
    meta.setdefault("organization", "")
    if not meta.get("date_stamp"):
        meta["date_stamp"] = date.today().isoformat()
        warnings.append(f"missing meta.date_stamp -> default '{meta['date_stamp']}'")
    meta.setdefault("confidential_label", "")
    s["meta"] = meta

    # Brand & asset defaults (with existence checks)
    brand = dict(s.get("brand") or {})
    tpl = brand.get("template_pptx")
    if tpl and not Path(tpl).exists():
        warnings.append(f"brand.template_pptx '{tpl}' not found -> using blank {s['aspect_ratio']} canvas")
        tpl = None
    elif not tpl:
        warnings.append(f"no template_pptx provided -> using blank {s['aspect_ratio']} canvas")
    brand["template_pptx"] = tpl

    logo = brand.get("logo_path")
    if logo and not Path(logo).exists():
        warnings.append(f"brand.logo_path '{logo}' not found -> skipped logo slot")
        logo = None
    brand["logo_path"] = logo

    # Layout & placement defaults — priority: user override (spec.brand.*) > style YAML > adapter fallback
    style_layout = dict(style.get("layout_defaults") or {})
    style_margins = dict(style_layout.get("margins") or {})
    valid_logo_pos = {"top_right", "top_left", "bottom_right", "bottom_left", "hidden"}
    pos = brand.get("logo_position") or style_layout.get("logo_position") or "top_right"
    if pos not in valid_logo_pos:
        warnings.append(f"unsupported logo_position '{pos}' -> default 'top_right'")
        pos = "top_right"
    brand["logo_position"] = pos
    brand["logo_height_in"] = float(brand.get("logo_height_in") or style_layout.get("logo_height_in") or 0.42)

    brand["layout"] = {
        "x_in": float(style_margins.get("x_in", MARGIN_X_IN)),
        "top_in": float(style_margins.get("top_in", HEADER_TOP_IN)),
        "footer_in": float(style_margins.get("footer_in", FOOTER_HEIGHT_IN)),
        "title_pt": float(style_layout.get("title_pt", 22)),
        "body_pt": float(style_layout.get("body_pt", max(14, min(20, int(style.get("min_font_pt", 14)))))),
        "show_header_section": bool(style_layout.get("show_header_section", True)),
        "show_footer": bool(style_layout.get("show_footer", True)),
    }

    if not brand.get("footer_text"):
        parts = [p for p in [meta.get("organization"), meta.get("title")] if p]
        brand["footer_text"] = " · ".join(parts) if parts else "anti-slop-kit"
    if "show_page_number" not in brand:
        brand["show_page_number"] = bool(style_layout.get("show_page_number", True))

    # Palette & font resolution (override > style YAML > global default)
    palette = DEFAULT_PALETTE.copy()
    palette.update(style.get("palette") or {})
    palette.update(brand.get("palette_override") or {})
    brand["palette"] = palette

    font_family = brand.get("font_override") or style.get("font_family") or SAFE_FONTS[lang]
    if lang == "ja" and font_family == "Arial":
        font_family = SAFE_FONTS["ja"]
        warnings.append("language='ja' with Latin font -> fallback 'Yu Gothic'")
    brand["font_family"] = font_family
    brand["min_font_pt"] = int(style.get("min_font_pt", 14))
    s["brand"] = brand

    # Per-slide defaults
    default_title_kind = style.get("title_kind", "topic_title")
    normalized_slides: list[dict[str, Any]] = []
    for idx, raw_slide in enumerate(s.get("slides") or [], start=1):
        sl = dict(raw_slide)
        sl.setdefault("index", idx)
        sl.setdefault("section", "")
        layout = sl.get("layout") or ("cover" if idx == 1 and len(s["slides"]) > 1 else "bullets")
        sl["layout"] = layout
        sl.setdefault("title", f"Slide {idx}")
        sl.setdefault("subtitle", "")
        sl.setdefault("title_kind", default_title_kind)
        sl.setdefault("bullets", [])
        sl.setdefault("images", [])
        sl.setdefault("callout", "")
        sl.setdefault("code_block", "")
        sl.setdefault("source_citation", "")
        sl.setdefault("speaker_notes", "")
        sl.setdefault("is_appendix", False)
        sl.setdefault("max_chars", DEFAULT_LAYOUT_MAX_CHARS.get(layout, 420))

        # Validate image paths cleanly
        clean_imgs = []
        for img in sl["images"]:
            img_path = img.get("path", "")
            if img_path and not Path(img_path).exists():
                warnings.append(f"slide {idx}: image '{img_path}' not found -> will draw placeholder")
            clean_imgs.append({"path": img_path, "caption": img.get("caption", ""), "fit": img.get("fit", "contain")})
        sl["images"] = clean_imgs

        # Warn on missing citation when required by style
        if style.get("require_citation") and not sl["source_citation"] and (
            layout in {"table", "chart", "metric_chart"} or str(layout).startswith("diagram_")
        ):
            warnings.append(f"slide {idx}: style '{s['style_id']}' requires source_citation")

        normalized_slides.append(sl)

    if not normalized_slides:
        normalized_slides.append({
            "index": 1,
            "section": "",
            "layout": "cover",
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "title_kind": default_title_kind,
            "bullets": [],
            "images": [],
            "callout": "",
            "code_block": "",
            "source_citation": "",
            "speaker_notes": "",
            "is_appendix": False,
            "max_chars": DEFAULT_LAYOUT_MAX_CHARS["cover"],
        })
        warnings.append("empty slides[] -> generated 1 default cover slide")

    s["slides"] = normalized_slides
    return s, warnings


def estimate_text_overflow(text: str, width_in: float, height_in: float, font_pt: float, lang: str = "vi") -> bool:
    """Rough char-capacity check to flag likely PPTX textbox overflow early."""
    if not text:
        return False
    char_width_factor = 0.95 if lang == "ja" else 0.56
    chars_per_line = max(1, int((width_in * 72) / max(1.0, font_pt * char_width_factor)))
    line_height_pt = font_pt * 1.38
    max_lines = max(1, int((height_in * 72) / line_height_pt))
    est_lines = sum(max(1, (len(p) + chars_per_line - 1) // chars_per_line) for p in text.splitlines())
    return est_lines > max_lines


# ---------------------------------------------------------------------------
# 2. python-pptx helpers (imported by styles/layouts/*)
# ---------------------------------------------------------------------------

def _require_pptx():
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt
        return Presentation, RGBColor, MSO_SHAPE, PP_ALIGN, Inches, Pt
    except ImportError as exc:
        raise RuntimeError(
            "Thiếu thư viện python-pptx. Cài bằng: pip install python-pptx"
        ) from exc


def hex_to_rgb(hex_color: str):
    _, RGBColor, *_ = _require_pptx()
    h = hex_color.lstrip("#")
    if len(h) != 6:
        h = "171A1F"
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def new_presentation(spec: dict[str, Any]):
    Presentation, _, _, _, Inches, _ = _require_pptx()
    tpl = spec["brand"].get("template_pptx")
    if tpl and Path(tpl).exists():
        prs = Presentation(tpl)
    else:
        prs = Presentation()
        w_in, h_in = ASPECT_RATIOS[spec["aspect_ratio"]]
        prs.slide_width = Inches(w_in)
        prs.slide_height = Inches(h_in)
    return prs


def add_blank_slide(prs):
    layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    return prs.slides.add_slide(layout)


def set_slide_background(slide, hex_color: str) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = hex_to_rgb(hex_color)


def add_accent_bar(slide, prs, hex_color: str, height_in: float = 0.06) -> None:
    _, _, MSO_SHAPE, _, Inches, _ = _require_pptx()
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(height_in))
    bar.fill.solid()
    bar.fill.fore_color.rgb = hex_to_rgb(hex_color)
    bar.line.fill.background()


def draw_logo(slide, prs, brand: dict[str, Any]) -> None:
    _, _, _, _, Inches, _ = _require_pptx()
    logo_path = brand.get("logo_path")
    pos = brand.get("logo_position", "top_right")
    if pos == "hidden" or not logo_path or not Path(logo_path).exists():
        return
    lay = brand.get("layout") or {}
    x_in = float(lay.get("x_in", MARGIN_X_IN))
    top_in = float(lay.get("top_in", HEADER_TOP_IN))
    h = Inches(float(brand.get("logo_height_in", 0.42)))
    pic = slide.shapes.add_picture(logo_path, Inches(x_in), Inches(top_in), height=h)
    w_in = prs.slide_width
    h_in = prs.slide_height
    if pos == "top_right":
        pic.left = w_in - pic.width - Inches(x_in)
        pic.top = Inches(max(0.18, top_in - 0.08))
    elif pos == "top_left":
        pic.left = Inches(x_in)
        pic.top = Inches(max(0.18, top_in - 0.08))
    elif pos == "bottom_right":
        pic.left = w_in - pic.width - Inches(x_in)
        pic.top = h_in - pic.height - Inches(0.18)
    elif pos == "bottom_left":
        pic.left = Inches(x_in)
        pic.top = h_in - pic.height - Inches(0.18)


def add_textbox(slide, left_in: float, top_in: float, width_in: float, height_in: float,
                text: str, font_family: str, font_pt: float, color_hex: str,
                bold: bool = False, align: str = "left"):
    _, _, _, PP_ALIGN, Inches, Pt = _require_pptx()
    align_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
    box = slide.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align_map.get(align, PP_ALIGN.LEFT)
    run = p.add_run()
    run.text = text
    run.font.name = font_family
    run.font.size = Pt(font_pt)
    run.font.bold = bold
    run.font.color.rgb = hex_to_rgb(color_hex)
    return box


def add_bullets(slide, left_in: float, top_in: float, width_in: float, height_in: float,
                bullets: list[str], font_family: str, font_pt: float, color_hex: str) -> None:
    _, _, _, _, Inches, Pt = _require_pptx()
    box = slide.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    tf = box.text_frame
    tf.word_wrap = True
    bold_pat = re.compile(r"\*\*(.+?)\*\*")
    for idx, item in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        cursor = 0
        prefix_run = p.add_run()
        prefix_run.text = "• "
        prefix_run.font.name = font_family
        prefix_run.font.size = Pt(font_pt)
        prefix_run.font.color.rgb = hex_to_rgb(color_hex)
        for m in bold_pat.finditer(item):
            if m.start() > cursor:
                r = p.add_run()
                r.text = item[cursor:m.start()]
                r.font.name = font_family
                r.font.size = Pt(font_pt)
                r.font.color.rgb = hex_to_rgb(color_hex)
            rb = p.add_run()
            rb.text = m.group(1)
            rb.font.name = font_family
            rb.font.size = Pt(font_pt)
            rb.font.bold = True
            rb.font.color.rgb = hex_to_rgb(color_hex)
            cursor = m.end()
        if cursor < len(item):
            r = p.add_run()
            r.text = item[cursor:]
            r.font.name = font_family
            r.font.size = Pt(font_pt)
            r.font.color.rgb = hex_to_rgb(color_hex)


def draw_header(slide, prs, slide_data: dict[str, Any], brand: dict[str, Any]) -> None:
    palette = brand["palette"]
    font = brand["font_family"]
    lay = brand.get("layout") or {}
    x_in = float(lay.get("x_in", MARGIN_X_IN))
    top_in = float(lay.get("top_in", HEADER_TOP_IN))
    w_in = prs.slide_width / 914400.0
    usable_w = w_in - 2 * x_in
    has_top_logo = bool(brand.get("logo_path")) and brand.get("logo_position") in {"top_left", "top_right"}
    logo_offset = 1.2 if has_top_logo else 0.0
    title_x = x_in + (logo_offset if has_top_logo and brand.get("logo_position") == "top_left" else 0.0)
    if lay.get("show_header_section", True) and slide_data.get("section"):
        add_textbox(slide, title_x, top_in, usable_w - logo_offset, 0.3,
                    slide_data["section"].upper(), font, 10, palette["accent"], bold=True)
        title_top = top_in + 0.30
    else:
        title_top = top_in + 0.06
    title_pt = float(lay.get("title_pt", 26 if slide_data.get("title_kind") == "hero_phrase" else 22))
    add_textbox(slide, title_x, title_top, usable_w - logo_offset,
                0.78, slide_data["title"], font, title_pt, palette["text"], bold=True)
    draw_logo(slide, prs, brand)


def draw_footer(slide, prs, slide_data: dict[str, Any], meta: dict[str, Any],
                brand: dict[str, Any], total_slides: int) -> None:
    lay = brand.get("layout") or {}
    if not lay.get("show_footer", True):
        return
    palette = brand["palette"]
    font = brand["font_family"]
    x_in = float(lay.get("x_in", MARGIN_X_IN))
    footer_h = float(lay.get("footer_in", FOOTER_HEIGHT_IN))
    w_in = prs.slide_width / 914400.0
    h_in = prs.slide_height / 914400.0
    top = h_in - footer_h - 0.12
    left_parts = [p for p in [slide_data.get("source_citation") or brand.get("footer_text"), meta.get("date_stamp")] if p]
    add_textbox(slide, x_in, top, w_in - 2.4, 0.3,
                " | ".join(left_parts), font, 9, palette["muted"])
    if brand.get("show_page_number", True):
        right_label = f"{slide_data['index']} / {total_slides}"
        if meta.get("confidential_label"):
            right_label = f"{meta['confidential_label']}  ·  {right_label}"
        add_textbox(slide, w_in - 2.4, top, 2.4 - x_in, 0.3,
                    right_label, font, 9, palette["muted"], align="right")


def add_table(slide, left_in: float, top_in: float, width_in: float, height_in: float,
              table_data: dict[str, Any], brand: dict[str, Any]) -> None:
    _, _, _, _, Inches, Pt = _require_pptx()
    headers = table_data.get("headers") or []
    rows = table_data.get("rows") or []
    if not headers or not rows:
        return
    palette = brand["palette"]
    font = brand["font_family"]
    shape = slide.shapes.add_table(len(rows) + 1, len(headers),
                                   Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    tbl = shape.table
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hex_to_rgb(palette["accent"])
        run = cell.text_frame.paragraphs[0].add_run()
        run.text = str(h_text)
        run.font.name = font
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = hex_to_rgb("#FFFFFF")
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hex_to_rgb("#FFFFFF" if r_idx % 2 == 1 else palette.get("surface", "#F6F4EE"))
            run = cell.text_frame.paragraphs[0].add_run()
            run.text = str(val)
            run.font.name = font
            run.font.size = Pt(10.5)
            run.font.color.rgb = hex_to_rgb(palette["text"])


def add_bar_chart(slide, left_in: float, top_in: float, width_in: float, height_in: float,
                  chart_data_dict: dict[str, Any], brand: dict[str, Any]) -> None:
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    _, _, _, _, Inches, _ = _require_pptx()
    labels = chart_data_dict.get("labels") or []
    values = chart_data_dict.get("values") or []
    if not labels or not values:
        return
    cd = CategoryChartData()
    cd.categories = labels
    cd.add_series(chart_data_dict.get("unit", "Value"), values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in), cd
    ).chart
    chart.has_legend = False
    try:
        series = chart.series[0]
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = hex_to_rgb(brand["palette"]["accent"])
    except Exception:
        pass


def add_image_safe(slide, left_in: float, top_in: float, max_w_in: float, max_h_in: float,
                   img_info: dict[str, Any], brand: dict[str, Any]) -> None:
    _, _, MSO_SHAPE, _, Inches, _ = _require_pptx()
    path = img_info.get("path", "")
    if path and Path(path).exists():
        pic = slide.shapes.add_picture(path, Inches(left_in), Inches(top_in))
        max_w = Inches(max_w_in)
        max_h = Inches(max_h_in)
        if pic.width > 0 and pic.height > 0:
            scale = min(max_w / pic.width, max_h / pic.height)
            pic.width = int(pic.width * scale)
            pic.height = int(pic.height * scale)
    else:
        ph = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left_in), Inches(top_in),
                                    Inches(max_w_in), Inches(max_h_in))
        ph.fill.solid()
        ph.fill.fore_color.rgb = hex_to_rgb(brand["palette"].get("surface", "#F6F4EE"))
        ph.line.color.rgb = hex_to_rgb(brand["palette"].get("border", "#DDD8CC"))
        add_textbox(slide, left_in + 0.15, top_in + max_h_in / 2 - 0.2, max_w_in - 0.3, 0.4,
                    f"[Missing image: {img_info.get('caption') or path or 'N/A'}]",
                    brand["font_family"], 10, brand["palette"]["muted"], align="center")


def extract_slide_text(pptx_path: str | Path) -> list[dict[str, Any]]:
    """Extract readable text, table cells, and speaker notes from an existing .pptx (for FIX/audit)."""
    Presentation, *_ = _require_pptx()
    prs = Presentation(str(pptx_path))
    slides_out: list[dict[str, Any]] = []
    for idx, slide in enumerate(prs.slides, start=1):
        texts: list[str] = []
        tables: list[list[list[str]]] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    texts.append(t)
            if shape.has_table:
                tbl_rows = [[c.text.strip() for c in r.cells] for r in shape.table.rows]
                tables.append(tbl_rows)
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        slides_out.append({"index": idx, "texts": texts, "tables": tables, "speaker_notes": notes})
    return slides_out


def replace_run_text_preserve_style(shape, old_text: str, new_text: str) -> int:
    """Replace text inside shape runs while preserving original font, size, color, and bold."""
    if not shape.has_text_frame or not old_text:
        return 0
    replaced = 0
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            if old_text in run.text:
                count = run.text.count(old_text)
                run.text = run.text.replace(old_text, new_text)
                replaced += count
    return replaced


def set_notes(slide, notes_text: str) -> None:
    if notes_text:
        tf = slide.notes_slide.notes_text_frame
        tf.text = notes_text


# ---------------------------------------------------------------------------
# 3. Built-in default renderer (used when custom layout is not yet written)
# ---------------------------------------------------------------------------

def render_default_slides(prs, spec: dict[str, Any]) -> None:
    brand = spec["brand"]
    meta = spec["meta"]
    palette = brand["palette"]
    font = brand["font_family"]
    lay = brand.get("layout") or {}
    x_in = float(lay.get("x_in", MARGIN_X_IN))
    w_in = prs.slide_width / 914400.0
    usable_w = w_in - 2 * x_in
    total = len(spec["slides"])

    for sl in spec["slides"]:
        slide = add_blank_slide(prs)
        set_slide_background(slide, palette["background"])
        add_accent_bar(slide, prs, palette["accent"])

        if sl["layout"] == "cover":
            draw_logo(slide, prs, brand)
            add_textbox(slide, x_in, 2.2, usable_w, 1.3,
                        sl["title"], font, 36, palette["text"], bold=True)
            sub = sl.get("subtitle") or meta.get("subtitle")
            if sub:
                add_textbox(slide, x_in, 3.6, usable_w, 0.6,
                            sub, font, 18, palette["muted"])
            info = " · ".join(p for p in [meta.get("presenter"), meta.get("organization"), meta.get("date_stamp")] if p)
            if info:
                add_textbox(slide, x_in, 4.7, usable_w, 0.4, info, font, 13, palette["accent"])
            set_notes(slide, sl.get("speaker_notes", ""))
            continue

        draw_header(slide, prs, sl, brand)
        body_top = 1.65
        body_pt = float(lay.get("body_pt", max(14, min(20, brand["min_font_pt"]))))

        layout_name = str(sl.get("layout") or "")
        if layout_name.startswith("diagram_") or layout_name in {"hero_metric", "statement"}:
            dg_path = LAYOUTS_DIR / "diagram_engine.py"
            if dg_path.exists():
                dg_spec = importlib.util.spec_from_file_location("slide_diagram_engine", dg_path)
                if dg_spec and dg_spec.loader:
                    dg = importlib.util.module_from_spec(dg_spec)
                    dg_spec.loader.exec_module(dg)
                    bg_hex = str(brand["palette"].get("background", "#FFFFFF")).lstrip("#")
                    try:
                        is_dark_bg = (0.299 * int(bg_hex[0:2], 16) + 0.587 * int(bg_hex[2:4], 16) + 0.114 * int(bg_hex[4:6], 16)) < 90
                    except Exception:
                        is_dark_bg = False
                    footer_top = (prs.slide_height / 914400.0) - 0.56
                    body_h = max(1.8, footer_top - body_top - 0.08)
                    if dg.render_diagram_body(slide, prs, sl, brand, x_in, body_top, usable_w, body_h, is_dark=is_dark_bg):
                        draw_footer(slide, prs, sl, meta, brand, total)
                        set_notes(slide, sl.get("speaker_notes", ""))
                        continue

        if sl.get("table"):
            add_table(slide, x_in, body_top, usable_w, 3.8, sl["table"], brand)
        elif sl.get("chart") and sl.get("hero_metric"):
            hm = sl["hero_metric"]
            add_textbox(slide, x_in, body_top + 0.4, 4.2, 1.0,
                        str(hm.get("value", "")), font, 48, palette["accent"], bold=True)
            add_textbox(slide, x_in, body_top + 1.45, 4.2, 0.5,
                        str(hm.get("label", "")), font, 14, palette["muted"])
            if sl.get("bullets"):
                add_bullets(slide, x_in, body_top + 2.15, 4.5, 2.4, sl["bullets"], font, 14, palette["text"])
            add_bar_chart(slide, x_in + 5.0, body_top, usable_w - 5.0, 4.2, sl["chart"], brand)
        elif sl.get("chart"):
            add_bar_chart(slide, x_in, body_top, usable_w, 4.4, sl["chart"], brand)
        elif sl.get("math_png_path") and Path(sl["math_png_path"]).exists():
            add_image_safe(slide, x_in, body_top + 0.5, usable_w * 0.46, 2.2,
                           {"path": sl["math_png_path"], "caption": "Equation"}, brand)
            add_bullets(slide, x_in + usable_w * 0.52, body_top + 0.2,
                        usable_w * 0.48, 4.0, sl["bullets"], font, body_pt, palette["text"])
        elif sl.get("bullets"):
            add_bullets(slide, x_in, body_top, usable_w, 4.5, sl["bullets"], font, body_pt, palette["text"])

        if sl.get("images") and not sl.get("math_png_path"):
            add_image_safe(slide, x_in, body_top + 3.2, 3.6, 1.7, sl["images"][0], brand)

        draw_footer(slide, prs, sl, meta, brand, total)
        set_notes(slide, sl.get("speaker_notes", ""))


def build_pptx(raw_spec: dict[str, Any], out_path: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    style, style_warns = load_style(raw_spec.get("style_id") or "standard-clean")
    spec, spec_warns = resolve_defaults(raw_spec, style)
    warnings = style_warns + spec_warns
    target_out = Path(out_path or spec["output_path"])

    if dry_run:
        return {"status": "DRY_RUN", "output_path": str(target_out), "warnings": warnings, "resolved_spec": spec}

    prs = new_presentation(spec)
    module_name = spec["style_id"].replace("-", "_")
    layout_file = LAYOUTS_DIR / f"{module_name}.py"
    used_layout = "default"

    if layout_file.exists():
        try:
            mod_spec = importlib.util.spec_from_file_location(f"slide_layout_{module_name}", layout_file)
            mod = importlib.util.module_from_spec(mod_spec)
            assert mod_spec and mod_spec.loader
            mod_spec.loader.exec_module(mod)
            mod.render(prs, spec, style)
            used_layout = module_name
        except NotImplementedError:
            warnings.append(f"layout '{module_name}' not implemented yet -> used built-in default renderer")
            render_default_slides(prs, spec)
    else:
        warnings.append(f"layout file '{layout_file.name}' missing -> used built-in default renderer")
        render_default_slides(prs, spec)

    target_out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(target_out))
    return {"status": "SAVED", "output_path": str(target_out), "layout_used": used_layout, "warnings": warnings}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build editable PPTX from slide_spec.json with safe defaults.")
    parser.add_argument("--spec", required=True, help="Path to slide_spec JSON file.")
    parser.add_argument("--out", default="", help="Output .pptx path (overrides spec.output_path).")
    parser.add_argument("--dry-run", action="store_true", help="Resolve defaults & print warnings without writing PPTX.")
    args = parser.parse_args()

    raw_spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    result = build_pptx(raw_spec, out_path=args.out or None, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
