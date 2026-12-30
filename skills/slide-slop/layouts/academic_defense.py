"""Declarative layout plan for academic-defense (Owner: Lê Minh).

Return a ZonePlan(template=..., slots=...) — pptx_adapter handles coordinates,
fonts, colors, overflow checks, and unrendered-content warnings.

`render` adds one thing the shared adapter does not do: a slide with `math_latex` gets an equation
that can be edited in PowerPoint. The PNG in `math_png_path` is kept as its fallback picture.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from render_math_omml import MathRenderError, add_formula  # noqa: E402
from pptx_adapter import ZonePlan, render_deck, resolve_zone_rect  # noqa: E402


def build_plan(slide: dict, style: dict) -> ZonePlan:
    if slide.get("layout") == "cover":
        return ZonePlan(template="cover", slots={"title": "title", "subtitle": "subtitle", "meta": "meta"})
    if slide.get("layout") == "closing":
        return ZonePlan(template="closing", slots={"main": "title", "meta": "subtitle"})
    if slide.get("math_latex") or slide.get("math_png_path"):
        formula = "math_png_path" if slide.get("math_png_path") else "math_latex"
        has_bullets = bool(slide.get("bullets"))
        has_table = bool(slide.get("table"))
        has_chart = bool(slide.get("chart"))
        has_images = bool(slide.get("images"))
        has_hero = bool(slide.get("hero_metric"))
        extras = [k for k in ("callout", "quote", "code_block") if slide.get(k)]
        if has_bullets and not any([has_table, has_chart, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": [formula], "right": ["bullets"] + extras})
        if has_bullets and has_images and not any([has_table, has_chart, has_hero]):
            return ZonePlan(
                template="two_col_wide_left",
                slots={"left": ["bullets"], "right": ["images", formula] + extras},
            )
        if has_bullets and has_table and not any([has_chart, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": ["bullets", formula], "right": ["table"] + extras})
        if has_bullets and has_chart and not any([has_table, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": ["bullets", formula], "right": ["chart"] + extras})
        main_items = [formula]
        for k in ("bullets", "table", "chart", "hero_metric", "images", "quote", "code_block", "callout"):
            if slide.get(k):
                main_items.append(k)
        return ZonePlan(template="single", slots={"main": main_items})
    if slide.get("chart") and slide.get("bullets"):
        return ZonePlan(template="two_col", slots={"left": ["chart"], "right": ["bullets"]})
    if slide.get("table"):
        return ZonePlan(template="single", slots={"main": ["table", "callout"]})
    return ZonePlan(template="single", slots={"main": ["bullets", "images", "callout"]})


def render(prs, spec: dict, style: dict) -> list[str]:
    first_new = len(prs.slides)  # a template file can already contain slides
    # A wrong picture path must not leave a "missing image" box under the equation.
    slides = [{**sl, "math_png_path": ""} if sl.get("math_latex") and not Path(sl.get("math_png_path") or "").is_file()
              else sl for sl in spec["slides"]]
    spec = {**spec, "slides": slides}
    warnings = render_deck(prs, spec, style, plan_fn=build_plan)
    width_in, height_in = prs.slide_width / 914400, prs.slide_height / 914400

    for slide, data in zip(list(prs.slides)[first_new:], spec["slides"]):
        plan = build_plan(data, style)
        zone = next((name for name, keys in plan.slots.items() if "math_png_path" in keys or "math_latex" in keys), None)
        if zone is None or not data.get("math_latex"):
            continue
        number, png = data["index"], data.get("math_png_path")
        rect = resolve_zone_rect(width_in, height_in, spec["brand"], plan.template, zone)
        drawn = [shape for shape in slide.shapes if shape.left == round(rect[0] * 914400) and shape.top == round(rect[1] * 914400)]
        try:
            placed = add_formula(slide, data["math_latex"], rect, png, color=spec["brand"]["palette"]["text"])
        except MathRenderError as exc:
            kept = "kept as a picture, not editable" if png else "NOT on the slide"
            warnings.append(f"slide {number}: formula {kept}: {exc}")
            continue
        for shape in drawn:  # the picture that the equation replaces
            shape._element.getparent().remove(shape._element)
        warnings = [w for w in warnings if w != f"slide {number}: unrendered content: ['math_latex']"]
        if not placed["fits"]:
            warnings.append(f"slide {number}: formula is too large for its zone at {placed['font_pt']:.0f}pt: split it")
    return warnings
