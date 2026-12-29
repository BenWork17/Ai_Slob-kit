"""Declarative layout plan for jp-corporate (Owner: Nguyễn Bá Nam).

Return a ZonePlan(template=..., slots=...) — pptx_adapter handles coordinates,
fonts, colors, overflow checks, and unrendered-content warnings.
Available templates: cover, closing, single, two_col, two_col_wide_left, metric_chart, top_bottom.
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
        return ZonePlan(template="top_bottom", slots={"top": ["table"], "bottom": ["bullets", "callout"]})
    if slide.get("chart") and slide.get("bullets"):
        return ZonePlan(template="two_col_wide_left", slots={"left": ["chart"], "right": ["bullets", "callout"]})
    return ZonePlan(template="single", slots={"main": ["bullets", "callout", "images"]})
