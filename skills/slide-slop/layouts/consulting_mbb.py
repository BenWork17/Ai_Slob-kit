"""Declarative layout plan for consulting-mbb (Owner: Nguyễn Văn Chương).

Return a ZonePlan(template=..., slots=...) — pptx_adapter handles coordinates,
fonts, colors, overflow checks, and unrendered-content warnings.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pptx_adapter import ZonePlan  # noqa: E402


def build_plan(slide: dict, style: dict) -> ZonePlan:
    if slide.get("layout") == "cover":
        return ZonePlan(template="cover", slots={"title": "title", "subtitle": "subtitle", "meta": "meta"})
    if slide.get("layout") == "closing":
        return ZonePlan(template="closing", slots={"main": "title", "meta": "subtitle"})
    if slide.get("math_png_path"):
        has_bullets = bool(slide.get("bullets"))
        has_table = bool(slide.get("table"))
        has_chart = bool(slide.get("chart"))
        has_images = bool(slide.get("images"))
        has_hero = bool(slide.get("hero_metric"))
        extras = [k for k in ("callout", "quote", "code_block") if slide.get(k)]
        if has_bullets and not any([has_table, has_chart, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": ["math_png_path"], "right": ["bullets"] + extras})
        if has_bullets and has_images and not any([has_table, has_chart, has_hero]):
            return ZonePlan(
                template="two_col_wide_left",
                slots={"left": ["bullets"], "right": ["images", "math_png_path"] + extras},
            )
        if has_bullets and has_table and not any([has_chart, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": ["bullets", "math_png_path"], "right": ["table"] + extras})
        if has_bullets and has_chart and not any([has_table, has_images, has_hero]):
            return ZonePlan(template="two_col", slots={"left": ["bullets", "math_png_path"], "right": ["chart"] + extras})
        main_items = ["math_png_path"]
        for k in ("bullets", "table", "chart", "hero_metric", "images", "quote", "code_block", "callout"):
            if slide.get(k):
                main_items.append(k)
        return ZonePlan(template="single", slots={"main": main_items})
    if slide.get("hero_metric") and slide.get("chart"):
        return ZonePlan(template="metric_chart", slots={"primary_left": ["hero_metric", "bullets"], "primary_right": ["chart"]})
    if slide.get("table") and slide.get("callout"):
        return ZonePlan(template="top_bottom", slots={"top": ["callout"], "bottom": ["table"]})
    if slide.get("chart") and slide.get("bullets"):
        return ZonePlan(template="two_col", slots={"left": ["bullets"], "right": ["chart"]})
    return ZonePlan(template="single", slots={"main": ["table", "bullets", "callout"]})
