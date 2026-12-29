"""Declarative layout plan for standard-clean (Owner: Nguyễn Đình Huy / LEAD).

Only declares WHICH content goes in WHICH zone — coordinates, font sizes,
colors, overflow checks, and unrendered-content warnings are handled by pptx_adapter.py.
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
    if slide.get("table"):
        return ZonePlan(template="single", slots={"main": ["table", "callout"]})
    if slide.get("hero_metric") and slide.get("chart"):
        return ZonePlan(template="metric_chart", slots={"primary_left": ["hero_metric", "bullets"], "primary_right": ["chart"]})
    if slide.get("chart") and slide.get("bullets"):
        return ZonePlan(template="two_col", slots={"left": ["bullets"], "right": ["chart"]})
    return ZonePlan(template="single", slots={"main": ["bullets", "callout", "images"]})
