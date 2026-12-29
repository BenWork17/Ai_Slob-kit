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
    if slide.get("hero_metric") and slide.get("chart"):
        return ZonePlan(template="metric_chart", slots={"primary_left": ["hero_metric", "bullets"], "primary_right": ["chart"]})
    if slide.get("table") and slide.get("callout"):
        return ZonePlan(template="top_bottom", slots={"top": ["callout"], "bottom": ["table"]})
    if slide.get("chart") and slide.get("bullets"):
        return ZonePlan(template="two_col", slots={"left": ["bullets"], "right": ["chart"]})
    return ZonePlan(template="single", slots={"main": ["table", "bullets", "callout"]})
