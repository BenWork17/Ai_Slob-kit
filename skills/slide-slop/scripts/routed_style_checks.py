"""Resolve a reviewed slide style and check applicable authored PPTX/spec rules."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

from core.route_request import load_registry
from core.score_engine import compute_file_sha256

ROOT = Path(__file__).resolve().parents[3]
CJK = re.compile(r"[\u3041-\u309f\u30a0-\u30ff\u3400-\u9fff]")


def load_review_rules(plan: dict, spec: dict | None, *, benchmark: bool = False,
                      keynote_variant: str | None = None) -> tuple[dict, dict]:
    if not isinstance(plan, dict) or plan.get("status") != "ROUTED" or plan.get("resolved_output") != "slide":
        raise ValueError("Need a ROUTED slide routing plan; resolve style before scoring")
    style_id = plan.get("resolved_style_id")
    packs = load_registry()["styles"]["slide"]["packs"]
    if not isinstance(style_id, str) or style_id not in packs:
        raise ValueError(f"Unregistered review style: {style_id!r}")
    registered = packs[style_id]["style_file"]
    if plan.get("style_file") != registered:
        raise ValueError(f"style_file does not match the registry for {style_id}")
    if spec is not None:
        if (not isinstance(spec, dict) or not isinstance(spec.get("slides"), list) or not spec["slides"]
                or any(not isinstance(slide, dict) for slide in spec["slides"])):
            raise ValueError("spec must contain a non-empty list of slide objects")
        if spec.get("style_id") != style_id and not benchmark:
            raise ValueError("Original spec style differs from routing plan; use --benchmark to compare another style")
    variant = None
    if style_id == "western-keynote":
        if keynote_variant not in (None, "strict", "corporate"):
            raise ValueError("Invalid Keynote variant")
        if spec and spec.get("style_id") == style_id:
            # Keep the structural gate in sync with the renderer's corporate-mode test.
            brand = spec.get("brand") or {}
            if not isinstance(brand, dict):
                raise ValueError("spec.brand must be an object")
            corporate = (any(brand.get(key) for key in ("corporate_theme", "brand_kit_path", "logo_variants"))
                         or bool(brand.get("company_name") and brand.get("logo_position_by_layout"))
                         or any(str(s.get("layout", "")).startswith(("corp_", "ndr_")) for s in spec["slides"]))
            inferred = "corporate" if corporate else "strict"
            if keynote_variant and keynote_variant != inferred and not benchmark:
                raise ValueError("Keynote variant conflicts with the original spec; compare it in --benchmark mode")
            variant = keynote_variant or inferred
        elif not keynote_variant:
            raise ValueError("Keynote without original spec needs --keynote-variant strict or corporate")
        else:
            variant = keynote_variant
    elif keynote_variant is not None:
        raise ValueError("--keynote-variant requires western-keynote")
    path = ROOT / registered
    rules = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    if rules.get("style_id") != style_id:
        raise ValueError(f"Style pack contents do not match {style_id}")
    return {"style_id":style_id,"style_file":registered,"style_sha256":compute_file_sha256(path),
            "priority_source":plan.get("priority_source"),"decision_reason":plan.get("decision_reason", []),
            "benchmark":benchmark,"keynote_variant":variant}, rules


def _tokens(text: str) -> int:
    return sum(any(c.isalnum() for c in word) for word in text.split())


def _fields(slide: dict, keys: tuple[str, ...]) -> str:
    out: list[str] = []
    def collect(value: Any) -> None:
        if isinstance(value, (str, int, float)) and not isinstance(value, bool):
            out.append(str(value))
        elif isinstance(value, list):
            for part in value:
                collect(part)
    for name in keys:
        collect(slide.get(name))
    return " ".join(out)


def run_style_checks(context: dict, rules: dict, *, stage: str, spec: dict | None = None,
                     pptx: Path | None = None) -> dict:
    """Return bounded, deck-level findings, not claims about final visible text."""
    if pptx is None and spec is None:
        return {"status":"NOT_CHECKED","checks":[],"findings":[],
                "limitations":["No original spec or PPTX structural input for this stage."]}
    style_id = context["style_id"]
    corporate = context["keynote_variant"] == "corporate"
    min_font = None if corporate or style_id == "academic-defense" else rules.get("min_font_pt")
    max_words = None if corporate else rules.get("max_words_per_slide")
    cjk_limit = None if corporate else rules.get("max_chars_jp_body")
    notes_required = rules.get("require_speaker_notes") is True
    findings: list[dict] = []
    checked: list[dict] = []
    problems: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, int] = defaultdict(int)
    limitations = ["No raster/layout inference: text clipping, contrast, palette semantics, and geometry need visual evidence."]
    if corporate or style_id == "academic-defense":
        limitations.append("Profile-specific run roles are not inferred for the font floor; Keynote Corporate does not use strict 25-word density.")
    if pptx is not None:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        p = Presentation(pptx)
        total = len(p.slides)
        if spec is not None and len(spec["slides"]) != total:
            raise ValueError("Original spec and PPTX have different slide counts")
        def shapes(collection):
            for shape in collection:
                if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                    yield from shapes(shape.shapes)
                else:
                    yield shape
        for n, slide in enumerate(p.slides, 1):
            frames = []
            for sh in shapes(slide.shapes):
                if sh.has_text_frame:
                    frames.append(sh.text_frame)
                if sh.has_table:
                    frames.extend(c.text_frame for r in sh.table.rows for c in r.cells if not c.is_spanned)
            values = [r for f in frames for pa in f.paragraphs for r in pa.runs if r.text.strip()]
            content = " ".join(f.text for f in frames)
            vs = [r.font.size.pt for r in values if r.font.size is not None]
            under = [pt for pt in vs if min_font is not None and pt < min_font]
            if min_font is not None and vs:
                seen["font_floor"] += 1
                if under: problems["font_floor"].append({"slide":n,"minimum_pt":min(under),"runs_below":len(under)})
            # For Japanese slide density prefer the explicit body fields in the spec;
            # inferring that every PPTX run is body would count titles and footers incorrectly.
            if max_words is not None and style_id in ("western-keynote", "standard-clean"):
                seen["density"] += 1
                count = _tokens(content)
                if count > max_words: problems["density"].append({"slide":n,"tokens":count})
            if notes_required:
                seen["notes"] += 1
                has = slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None
                if not has or not slide.notes_slide.notes_text_frame.text.strip(): problems["notes"].append({"slide":n})
            for effect, xml in (("gradient", "gradFill"), ("glow", "glow")):
                if effect in rules.get("forbidden", []):
                    seen[effect] += 1
                    if slide._element.xpath(f".//a:{xml}"):
                        problems[effect].append({"slide":n})
        limitations.append("Font checks cover explicit run sizes only; chart axes, inherited sizes and effects may need render review.")
        if style_id not in ("western-keynote", "standard-clean"):
            limitations.append("JP/academic body density is not inferred from authored PPTX geometry.")
    else:
        total = len(spec["slides"])
        for n, s in enumerate(spec["slides"], 1):
            if not isinstance(s, dict):
                raise ValueError(f"spec slide {n} must be an object")
            # Only clearly mapped text fields. Embedded diagrams, charts, tables and images are not counted here.
            keys = ("title", "subtitle", "section", "bullets", "callout", "source_citation") if style_id == "western-keynote" else ("bullets", "callout")
            text = _fields(s, keys)
            if max_words is not None and text.strip():
                seen["density"] += 1
                count = _tokens(text)
                limit = cjk_limit if cjk_limit and CJK.search(text) else max_words
                reading = len(CJK.findall(text)) if limit != max_words else count
                if reading > limit: problems["density"].append({"slide":n,"value":reading,"limit":limit})
            if notes_required:
                seen["notes"] += 1
                if not str(s.get("speaker_notes") or "").strip(): problems["notes"].append({"slide":n})
        limitations.append("Spec density is a lower bound for mapped text fields; font/effects require PPTX.")

    definitions = {
        "font_floor": ("SLIDE-FONT-04","typography",min_font,"Increase text below the style floor or move detail out of the slide."),
        "density": ("SLIDE-WORD-05","density",{"words":max_words,"jp_chars":cjk_limit},"Reduce on-slide text without dropping source facts."),
        "notes": ("require_speaker_notes","layout",True,"Add real speaker notes for each affected slide."),
        "gradient": ("SLIDE-VIS-03","visual","no direct gradient","Remove the gradient or use the approved solid style color."),
        "glow": ("SLIDE-VIS-03","visual","no direct glow","Remove the glow."),
    }
    for key,(rule_id,cat,limit,fix) in definitions.items():
        rows = problems[key]
        checked.append({"check_id":key,"rule_id":rule_id,"limit":limit,"slides_checked":seen[key],
                        "status":"FAIL" if rows else "PASS_PARTIAL" if seen[key] else "NOT_CHECKED","evidence":rows})
        if not rows:
            continue
        n = len(rows)
        penalty = 8 if n == 1 else 15 if n*2 >= total else 12
        findings.append({"id":f"auto:{key}:{stage}","check_id":key,"rule_id":rule_id,"category":cat,"severity":"WARNING",
                         "layer":"script","scope":"presentation","rounds":[stage],"location":", ".join(f"slide {r['slide']}" for r in rows),
                         "evidence":f"{key}, limit={limit!r}: {rows!r}","impact":"Verified exception to the selected style.",
                         "fix":fix,"penalty":penalty,"score_scope":"delivery_notes" if key == "notes" else "design"})
    return {"status":"PARTIAL" if any(seen.values()) else "NOT_CHECKED",
            "checks":checked,"findings":findings,"limitations":limitations}
