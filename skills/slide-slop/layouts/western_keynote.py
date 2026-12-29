"""Declarative layout plan for western-keynote (Owner: Phan Gia Bảo).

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
        return ZonePlan(template="cover", slots={"title": "title", "subtitle": "subtitle"})
    if slide.get("layout") == "closing":
        return ZonePlan(template="closing", slots={"main": "title"})
    if slide.get("quote"):
        return ZonePlan(template="single", slots={"main": ["quote"]})
    if slide.get("hero_metric") and slide.get("chart"):
        return ZonePlan(template="metric_chart", slots={"primary_left": ["hero_metric"], "primary_right": ["chart"]})
    if slide.get("hero_metric"):
        return ZonePlan(template="single", slots={"main": ["hero_metric"]})
    return ZonePlan(template="single", slots={"main": ["bullets"]})
