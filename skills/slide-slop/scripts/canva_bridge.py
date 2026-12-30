"""Canva payload builder, post-generation anti-slop verifier, and MCP sequence planner.

Works offline without network access or Canva SDK:
1. build_create_design_payload(): slide_spec.json -> Canva MCP `create-design` payload
   (matches exact schema: brief, format, outline.sections[], optional brand_kit_id, references, user_intent).
2. build_autofill_payload(): slide_spec.json + get-brand-template-dataset schema -> Canva MCP
   `autofill-design` payload with exact-match keys, type checks, chart_data conversion, and anti-fabrication guards.
3. verify_canva_design(): compiles `read-design` JSON against slide_spec.json/source/evidence and
   emits SLIDE-CANVA-01..04 findings + 3-tier Slop Score.
4. plan_canva_sequence(): produces ordered Canva MCP tool steps for the selected template strategy.

Usage:
    python skills/slide-slop/scripts/canva_bridge.py build-payload \\
        --spec .anti-slop/slide_spec.json --mode create-design --out .anti-slop/canva_payload.json

    python skills/slide-slop/scripts/canva_bridge.py build-payload \\
        --spec .anti-slop/slide_spec.json --mode autofill \\
        --dataset-schema .anti-slop/canva_template_dataset.json \\
        --brand-template-id BT123 --out .anti-slop/canva_payload.json

    python skills/slide-slop/scripts/canva_bridge.py verify \\
        --spec .anti-slop/slide_spec.json --canva-read .anti-slop/canva_read_design.json \\
        --out .anti-slop/canva_verify_report.json \\
        --findings-out .anti-slop/slop_findings.json

    python skills/slide-slop/scripts/canva_bridge.py plan-canva-sequence \\
        --selection .anti-slop/template_selection.json --out .anti-slop/canva_sequence.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(SKILL_DIR / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.score_engine import compute_score  # noqa: E402
import formula_mapper as fm  # noqa: E402

GLOBAL_RULES_PATH = ROOT / "contracts" / "global_anti_slop.yaml"
AF_RULES_PATH = SKILL_DIR / "references" / "anti_fabrication_rules.yaml"

NUM_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"([+-]?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|[+-]?\d+(?:[.,]\d+)?)"
    r"(\s*%)?"
)
PLACEHOLDER_PATTERNS = [
    re.compile(r"\[cần\s+bổ\s+sung[^\]]*\]", re.IGNORECASE),
    re.compile(r"\blorem\s+ipsum\b", re.IGNORECASE),
    re.compile(r"\bclick\s+to\s+add\b", re.IGNORECASE),
    re.compile(r"\buntitled(?:\s+(?:presentation|design|deck|slide))?\b", re.IGNORECASE),
    re.compile(r"\[insert[^\]]*\]", re.IGNORECASE),
    re.compile(r"\b(?:TBD|TODO)\b"),
    re.compile(r"\bplaceholder\b", re.IGNORECASE),
]
RAW_LATEX_RE = re.compile(r"(\\[a-zA-Z]+\{[^}]*\}|\\\[[^\]]+\]|\\\(.+?\\\))")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")

CANVA_PLACEHOLDER_RISK_CUES = (
    "headline", "title", "subtitle", "tagline", "cta", "call", "price", "date",
    "company", "organization", "brand", "presenter", "author", "contact", "email", "phone",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm_text(s: Any) -> str:
    s = unicodedata.normalize("NFKC", str(s or ""))
    return re.sub(r"\s+", " ", s).strip().lower()


def _strip_accents(s: Any) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    return re.sub(r"\s+", " ", s).strip().lower()


def _read_json(path: str | Path | None) -> Any:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _write_json(path: str | Path | None, data: Any) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _parse_num(raw: str) -> float | None:
    s = str(raw or "").strip().replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3 and s[0] != "0"):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif "." in s:
        parts = s.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3 and s[0] != "0" and parts[0] != "0"):
            s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def _number_candidates(raw: str, has_percent: bool = False) -> set[str]:
    """Return normalized matching tokens for flexible formatting comparison (1,000 == 1000 == 1.000)."""
    s = str(raw or "").strip().replace(" ", "")
    if not s:
        return set()
    cands: set[str] = {s}
    # Strip leading + sign for comparison
    if s.startswith("+"):
        s_no_plus = s[1:]
        cands.add(s_no_plus)
    else:
        s_no_plus = s

    # Remove thousand separators aggressively
    digits_only = s_no_plus.replace(",", "").replace(".", "")
    if digits_only and digits_only.lstrip("-").isdigit():
        cands.add(digits_only)

    val = _parse_num(s_no_plus)
    if val is not None:
        if float(val).is_integer():
            cands.add(str(int(val)))
        else:
            cands.add(f"{round(val, 6):g}")
            # Also try treating dot/comma as decimal vs thousand
        for alt in _alt_numeric_interpretations(s_no_plus):
            if alt is not None:
                if float(alt).is_integer():
                    cands.add(str(int(alt)))
                else:
                    cands.add(f"{round(alt, 6):g}")
    if has_percent:
        cands |= {c + "%" for c in list(cands)}
    return {c for c in cands if c}


def _alt_numeric_interpretations(raw_no_sign: str) -> list[float]:
    out: list[float] = []
    if "," in raw_no_sign or "." in raw_no_sign:
        # Try decimal swap (e.g. 1.234 <-> 1,234)
        swapped = raw_no_sign.replace(",", "_").replace(".", ",").replace("_", ".")
        v = _parse_num(swapped)
        if v is not None:
            out.append(v)
    return out


# ---------------------------------------------------------------------------
# 1. create-design payload builder
# ---------------------------------------------------------------------------

def _summarize_slide_extras(sl: dict[str, Any]) -> list[str]:
    extras: list[str] = []
    if sl.get("callout"):
        extras.append(f"Callout: {sl['callout']}")
    hm = sl.get("hero_metric")
    if isinstance(hm, dict) and (hm.get("value") or hm.get("label")):
        extras.append(f"Hero metric: {hm.get('value', '')} {hm.get('label', '')}".strip())
    ch = sl.get("chart")
    if isinstance(ch, dict):
        labels = ch.get("labels") or ch.get("categories") or ch.get("x_labels") or []
        vals = ch.get("values") or []
        if labels or vals:
            extras.append(f"Chart data (preserve exact values): {labels} -> {vals}")
        elif ch.get("series"):
            extras.append(f"Chart series (preserve exact values): {ch.get('series')}")
    tbl = sl.get("table")
    if isinstance(tbl, dict) and (tbl.get("headers") or tbl.get("rows")):
        extras.append(f"Table ({len(tbl.get('rows') or [])} rows): headers={tbl.get('headers')}")
    if sl.get("source_citation"):
        extras.append(f"Source: {sl['source_citation']}")
    if sl.get("math_png_path"):
        extras.append(
            "Formula is rendered as a separate transparent PNG image; insert the math image asset instead of retyping formula text."
        )
    return extras


def _validate_spec_for_payload(slide_spec: dict[str, Any], final: bool = False) -> tuple[list[str], list[str]]:
    warnings: list[str] = []
    errors: list[str] = []
    slides = slide_spec.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("slide_spec.slides must be a non-empty array.")
        return warnings, errors

    for i, sl in enumerate(slides, start=1):
        if not isinstance(sl, dict):
            errors.append(f"slide {i} is not an object.")
            continue
        if not str(sl.get("title") or "").strip():
            errors.append(f"slide {i} is missing required title.")

    serialized = json.dumps(slide_spec, ensure_ascii=False)
    if PLACEHOLDER_PATTERNS[0].search(serialized):
        msg = "slide_spec contains unresolved placeholder '[cần bổ sung: ...]'."
        if final:
            errors.append(msg)
        else:
            warnings.append(msg + " (allowed in draft, forbidden in final).")
    visible_formula_spans = fm.collect_visible_formula_spans(slide_spec)
    raw_latex_items = [sp for sp in visible_formula_spans if sp.get("kind") == "raw_latex"]
    unicode_items = [sp for sp in visible_formula_spans if sp.get("kind") != "raw_latex"]
    if raw_latex_items:
        slides_with = sorted({int(sp["slide"]) for sp in raw_latex_items})
        msg = f"slide_spec contains raw LaTeX on slide(s) {slides_with}; render to math_png_path before final Canva generation."
        if final:
            errors.append(msg)
        else:
            warnings.append(msg)
    if unicode_items:
        slides_with = sorted({int(sp["slide"]) for sp in unicode_items})
        msg = f"slide_spec contains unrendered Unicode formula text on slide(s) {slides_with}; map through render_math_png to math_png_path."
        if final:
            errors.append(msg)
        else:
            warnings.append(msg)

    tmpl = slide_spec.get("template") if isinstance(slide_spec.get("template"), dict) else {}
    sm = str(tmpl.get("surface_mode") or "").strip().lower()
    if not sm or sm in {"ask", "unknown"}:
        warnings.append("surface_mode is not set; ask user light/dark/mixed when setting up a new deck/brand.")
    return warnings, errors


def _spec_math_color(slide_spec: dict[str, Any]) -> str:
    brand = slide_spec.get("brand") or {}
    palette = brand.get("palette_override") or brand.get("palette") or {}
    return str(palette.get("text") or fm.DEFAULT_COLOR)


def _prepare_spec_for_canva(
    slide_spec: dict[str, Any],
    *,
    render_math: bool = True,
    math_out_dir: str | Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    math_color = _spec_math_color(slide_spec)
    res = fm.map_slide_spec_math(
        slide_spec,
        out_dir=math_out_dir,
        render=render_math,
        detect_inline=True,
        color=math_color,
    )
    return res["spec"], res["math_assets"], res["warnings"]


def build_create_design_payload(
    slide_spec: dict[str, Any],
    profile: dict[str, Any] | None = None,
    selection: dict[str, Any] | None = None,
    brand_kit_id: str | None = None,
    reference_ids: list[str] | None = None,
    final: bool = False,
    math_out_dir: str | Path | None = None,
    render_math: bool = True,
) -> dict[str, Any]:
    """Build payload matching the Canva MCP `create-design` tool schema exactly."""
    mapped_spec, math_assets, math_warnings = _prepare_spec_for_canva(
        slide_spec, render_math=render_math, math_out_dir=math_out_dir
    )
    slide_spec = mapped_spec
    warnings, errors = _validate_spec_for_payload(slide_spec, final=final)
    warnings = list(math_warnings) + warnings
    if math_assets and not render_math:
        warnings.insert(0, "Math rendering disabled (--no-math-render); formula PNG paths were planned but not written to disk.")
    if final and any("failed to render formula PNG" in w for w in math_warnings):
        errors.append("One or more slide formulas failed to render to math_png_path; fix before final Canva generation.")
    slides = list(slide_spec.get("slides") or [])
    meta = dict(slide_spec.get("meta") or {})
    aspects = str(slide_spec.get("aspect_ratio") or "16:9")
    fmt = "Presentation (4:3)" if aspects == "4:3" else "Presentation (16:9)"

    sections: list[dict[str, Any]] = []
    for idx, sl in enumerate(slides, start=1):
        title = str(sl.get("title") or f"Slide {idx}").strip()
        desc_parts: list[str] = []
        if sl.get("subtitle"):
            desc_parts.append(str(sl["subtitle"]).strip())
        if sl.get("section"):
            desc_parts.append(f"Section: {sl['section']}")
        if sl.get("code_block"):
            desc_parts.append(f"Code block: {str(sl['code_block']).strip()}")
        quote = sl.get("quote")
        if isinstance(quote, dict) and quote.get("text"):
            desc_parts.append(f"Quote: {quote.get('text')} — {quote.get('author', '')}".strip())
        desc_parts.extend(_summarize_slide_extras(sl))
        description = ". ".join(p for p in desc_parts if p).strip()
        points = [str(b).strip() for b in (sl.get("bullets") or []) if str(b).strip()]

        sec: dict[str, Any] = {"title": title}
        if description:
            sec["description"] = description
        if points:
            sec["points"] = points
        sections.append(sec)

    # Compose brief from spec + profile + selection
    brief_parts: list[str] = []
    deck_title = str(meta.get("title") or (sections[0]["title"] if sections else "Presentation")).strip()
    brief_parts.append(f"Create a {aspects} presentation titled '{deck_title}'.")
    if meta.get("subtitle"):
        brief_parts.append(f"Subtitle: {meta['subtitle']}.")
    if profile:
        bits = []
        for k in ("language", "density", "tone"):
            if profile.get(k):
                bits.append(f"{k}={profile[k]}")
        if profile.get("domains"):
            bits.append("domains=" + ", ".join(str(d) for d in profile["domains"][:3]))
        if profile.get("purposes"):
            bits.append("purposes=" + ", ".join(str(p) for p in profile["purposes"][:3]))
        if profile.get("surface_mode_hint") and profile["surface_mode_hint"] != "unknown":
            bits.append(f"surface_mode={profile['surface_mode_hint']}")
        if bits:
            brief_parts.append("Content profile: " + "; ".join(bits) + ".")
    if selection:
        sel_name = selection.get("selected_name") or selection.get("archetype_id")
        if sel_name:
            brief_parts.append(f"Template direction: {sel_name}.")
    brief_parts.append(
        "Follow the supplied outline faithfully; preserve all numbers, units, citations, and proper nouns verbatim; "
        "do not invent metrics, sources, or claims; avoid purple gradients, 3D gimmicks, and emoji spam."
    )
    brief = " ".join(brief_parts)

    # Sanitize optional fields
    tmpl = slide_spec.get("template") if isinstance(slide_spec.get("template"), dict) else {}
    kit_id = brand_kit_id or tmpl.get("brand_kit_id") or (profile or {}).get("brand_kit_id")
    refs: list[str] = []
    if tmpl.get("canva_template_id"):
        refs.append(str(tmpl["canva_template_id"]))
    if tmpl.get("canva_design_id"):
        refs.append(str(tmpl["canva_design_id"]))
    for rid in reference_ids or []:
        if rid:
            refs.append(str(rid))
    # Deduplicate preserving order, cap at 10 (Canva schema maxItems=10)
    dedup_refs: list[str] = []
    for r in refs:
        if r not in dedup_refs:
            dedup_refs.append(r)
    if len(dedup_refs) > 10:
        warnings.append(f"references truncated from {len(dedup_refs)} to 10 (Canva maxItems).")
        dedup_refs = dedup_refs[:10]

    user_intent = f"Create {aspects} presentation '{deck_title}' with anti-slop content guardrails and supplied outline"
    if len(user_intent) > 255:
        user_intent = user_intent[:252] + "..."

    payload: dict[str, Any] = {
        "brief": brief,
        "format": fmt,
        "outline": {"sections": sections},
    }
    if kit_id:
        payload["brand_kit_id"] = str(kit_id)
    if dedup_refs:
        payload["references"] = dedup_refs
    payload["user_intent"] = user_intent

    return {
        "mode": "create-design",
        "payload": payload,
        "math_assets": math_assets,
        "warnings": warnings,
        "errors": errors,
        "checks": {
            "slide_count": len(slides),
            "section_count": len(sections),
            "has_brand_kit_id": bool(kit_id),
            "reference_count": len(dedup_refs),
            "format": fmt,
            "math_asset_count": len(math_assets),
        },
    }


# ---------------------------------------------------------------------------
# 2. autofill-design payload builder
# ---------------------------------------------------------------------------

def _extract_dataset_fields(dataset_schema: Any) -> list[dict[str, str]]:
    """Normalize various get-brand-template-dataset / get-design-dataset shapes to [{name, type}]."""
    if not dataset_schema:
        return []
    if isinstance(dataset_schema, list):
        out: list[dict[str, str]] = []
        for item in dataset_schema:
            if isinstance(item, dict):
                nm = item.get("name") or item.get("field_name") or item.get("id") or item.get("key")
                tp = item.get("type") or item.get("field_type") or "text"
                if nm:
                    out.append({"name": str(nm), "type": str(tp).lower()})
            elif isinstance(item, str) and item.strip():
                out.append({"name": item.strip(), "type": "text"})
        return out

    if isinstance(dataset_schema, dict):
        for key in ("fields", "data_fields", "dataset_fields", "elements", "items"):
            val = dataset_schema.get(key)
            if isinstance(val, (list, dict)):
                parsed = _extract_dataset_fields(val)
                if parsed:
                    return parsed
        for key in ("dataset", "data", "template_dataset"):
            val = dataset_schema.get(key)
            if isinstance(val, (list, dict)):
                parsed = _extract_dataset_fields(val)
                if parsed:
                    return parsed
        # Mapping style: {field_name: {type: text, ...}}
        meta_keys = {"version", "design_id", "template_id", "brand_template_id", "id", "name", "title", "pages"}
        out = []
        for k, v in dataset_schema.items():
            if str(k).lower() in meta_keys:
                continue
            if isinstance(v, dict) and ("type" in v or "field_type" in v or "label" in v):
                tp = str(v.get("type") or v.get("field_type") or "text").lower()
                out.append({"name": str(k), "type": tp})
            elif isinstance(v, str) and v.strip() and len(dataset_schema) <= 40:
                pass  # likely metadata string, skip guessing
        return out
    return []


def _slide_bullets_text(sl: dict[str, Any]) -> str:
    bullets = sl.get("bullets") or []
    if isinstance(bullets, str):
        return bullets.strip()
    return "\n".join(f"• {str(b).strip()}" for b in bullets if str(b).strip())


def _chart_to_canva_data(chart: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """Convert slide_spec chart dict to Canva chart_data rows (strings/numbers, max 100x20)."""
    warnings: list[str] = []
    if not isinstance(chart, dict):
        return None, ["chart is not an object"]

    rows: list[list[dict[str, Any]]] = []

    def _num_cell(val: Any) -> dict[str, Any] | None:
        if isinstance(val, bool):
            return None
        if isinstance(val, (int, float)):
            return {"type": "number", "value": val}
        if isinstance(val, str):
            s = val.strip().replace(",", "").replace("%", "")
            try:
                f = float(s)
                if float(f).is_integer() and s.lstrip("+-").isdigit():
                    return {"type": "number", "value": int(f)}
                return {"type": "number", "value": f}
            except ValueError:
                return None
        return None

    def _str_cell(val: Any) -> dict[str, Any]:
        return {"type": "string", "value": str(val if val is not None else "")}

    # Case A: categories/labels/x_labels + values or series
    categories = chart.get("categories") or chart.get("labels") or chart.get("x_labels")
    series = chart.get("series")
    if isinstance(categories, list) and categories and isinstance(series, list) and series:
        header = [_str_cell(chart.get("x_title") or "Category")]
        valid_series = [s for s in series if isinstance(s, dict) and isinstance(s.get("values"), list)]
        if not valid_series:
            return None, ["chart.series has no valid series with values[]"]
        for idx, s in enumerate(valid_series):
            header.append(_str_cell(s.get("name") or f"Series {idx + 1}"))
        n_cat = len(categories)
        for s in valid_series:
            n_cat = min(n_cat, len(s["values"]))
        rows.append(header)
        for ci in range(n_cat):
            row = [_str_cell(categories[ci])]
            for s in valid_series:
                nc = _num_cell(s["values"][ci])
                if nc is None:
                    row.append(_str_cell(s["values"][ci]))
                else:
                    row.append(nc)
            rows.append(row)
    elif isinstance(categories, list) and categories and isinstance(chart.get("values"), list) and chart["values"]:
        labels = categories
        vals = chart["values"]
        disp = chart.get("display_values") or []
        unit = chart.get("unit") or ""
        n = min(len(labels), len(vals))
        rows.append([_str_cell(chart.get("x_title") or "Category"), _str_cell(chart.get("y_title") or unit or "Value")])
        for i in range(n):
            nc = _num_cell(vals[i])
            if nc is None:
                warnings.append(f"chart value at index {i} is non-numeric ({vals[i]!r}); omitted from chart_data.")
                continue
            rows.append([_str_cell(labels[i]), nc])
    elif isinstance(chart.get("headers"), list) and isinstance(chart.get("rows"), list) and chart["rows"]:
        rows.append([_str_cell(h) for h in chart["headers"]])
        for r in chart["rows"]:
            row = []
            for cell in r:
                nc = _num_cell(cell)
                row.append(nc if nc is not None else _str_cell(cell))
            rows.append(row)
    elif isinstance(chart.get("rows"), list) and chart["rows"] and isinstance(chart["rows"][0], list):
        for r in chart["rows"]:
            row = []
            for cell in r:
                if isinstance(cell, dict) and cell.get("type") in {"string", "number"} and "value" in cell:
                    row.append(cell)
                else:
                    nc = _num_cell(cell)
                    row.append(nc if nc is not None else _str_cell(cell))
            rows.append(row)
    else:
        return None, ["unsupported chart shape for Canva chart_data conversion"]

    if not rows:
        return None, ["chart_data has no rows"]

    # Validate uniform row length & Canva limits
    if len(rows) > 100:
        warnings.append(f"chart_data rows={len(rows)} exceeds Canva limit 100; truncated.")
        rows = rows[:100]
    max_cols = max(len(r) for r in rows)
    if max_cols > 20:
        warnings.append(f"chart_data cols={max_cols} exceeds Canva limit 20; truncated.")
        rows = [r[:20] for r in rows]
        max_cols = 20
    norm_rows = []
    for r in rows:
        if len(r) < max_cols:
            r = r + [{"type": "string", "value": ""}] * (max_cols - len(r))
        norm_rows.append({"cells": r[:max_cols]})
    if len(norm_rows) < 2:
        return None, ["chart_data must contain header row + at least one data row"]
    return {"rows": norm_rows}, warnings


def _normalize_field_type(raw_type: str) -> str:
    t = str(raw_type or "text").strip().lower()
    if t in {"image", "video", "chart", "text"}:
        return t
    if "chart" in t:
        return "chart"
    if "image" in t or "photo" in t:
        return "image"
    if "video" in t:
        return "video"
    return "text"


def _resolve_fields_from_spec(
    slide_spec: dict[str, Any],
    fields: list[dict[str, str]],
    field_map: dict[str, Any] | None,
    final: bool,
) -> tuple[dict[str, dict[str, Any]], list[str], list[str], list[str], list[str], list[str]]:
    """Map dataset fields to exact-match Canva autofill values."""
    meta = dict(slide_spec.get("meta") or {})
    slides = [s for s in (slide_spec.get("slides") or []) if isinstance(s, dict)]
    explicit_map = dict(field_map or slide_spec.get("canva_field_map") or {})

    charts: list[dict[str, Any]] = []
    for sl in slides:
        if isinstance(sl.get("chart"), dict) and sl["chart"]:
            charts.append(sl["chart"])
    if isinstance(slide_spec.get("chart_draft"), dict) and slide_spec["chart_draft"]:
        charts.append(slide_spec["chart_draft"])

    all_slides_text = "\n".join(
        " ".join(
            str(x)
            for x in (
                [sl.get("title", ""), sl.get("subtitle", ""), sl.get("callout", "")]
                + list(sl.get("bullets") or [])
            )
        )
        for sl in slides
    ).strip()

    # Asset lookup (explicitly provided only — never fabricate asset IDs)
    asset_map: dict[str, str] = {}
    brand = slide_spec.get("brand") or {}
    for k in ("cover_image_asset_id", "logo_asset_id", "hero_image_asset_id"):
        if brand.get(k):
            asset_map[k] = str(brand[k])
    for sl in slides:
        for img in sl.get("images") or []:
            if isinstance(img, dict):
                aid = img.get("asset_id")
                if aid:
                    nm = str(img.get("path") or "image")
                    asset_map[nm] = str(aid)
                    asset_map[Path(nm).stem] = str(aid)

    # Math formula image lookup (explicitly provided asset IDs only — never fabricate).
    math_asset_map_raw = slide_spec.get("math_asset_map") if isinstance(slide_spec.get("math_asset_map"), dict) else {}
    math_asset_map: dict[str, str] = {}
    for k, v in math_asset_map_raw.items():
        if isinstance(v, dict):
            aid = v.get("asset_id") or v.get("math_asset_id") or v.get("canva_asset_id") or v.get("id")
            if aid:
                math_asset_map[str(k).strip().lower()] = str(aid)
        elif v:
            math_asset_map[str(k).strip().lower()] = str(v)

    def _norm_key(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().lower()).strip("_")

    normalized_math_map: dict[str, str] = {}
    stem_math_map: dict[str, str] = {}
    for mk, mv in math_asset_map.items():
        normalized_math_map[_norm_key(mk)] = mv
        stem = Path(mk).stem.lower()
        if stem:
            stem_math_map[stem] = mv

    def _math_map_lookup(*keys: str) -> str | None:
        for k in keys:
            if not k:
                continue
            kl = str(k).strip().lower()
            if not kl:
                continue
            if kl in math_asset_map:
                return math_asset_map[kl]
            nk = _norm_key(kl)
            if nk and nk in normalized_math_map:
                return normalized_math_map[nk]
            stem = Path(kl).stem.lower()
            if stem and stem in stem_math_map:
                return stem_math_map[stem]
        return None

    def _math_direct_field_asset(fname: str) -> str | None:
        return _math_map_lookup(fname, _norm_key(fname))

    math_slide_by_no: dict[int, tuple[int, dict[str, Any]]] = {}
    for pos, sl in enumerate(slides, start=1):
        try:
            sl_no = int(sl.get("index") or pos)
        except (TypeError, ValueError):
            sl_no = pos
        math_slide_by_no[pos] = (sl_no, sl)
        math_slide_by_no.setdefault(sl_no, (sl_no, sl))

    def _math_entry_for_slide(sl_no: int, sl: dict[str, Any]) -> dict[str, Any] | None:
        p = str(sl.get("math_png_path") or "").strip()
        for entry in (slide_spec.get("math_assets") or []):
            if not isinstance(entry, dict):
                continue
            try:
                eno = int(entry.get("slide") or entry.get("index") or 0)
            except (TypeError, ValueError):
                eno = 0
            epath = str(entry.get("path") or entry.get("math_png_path") or "").strip()
            if eno == sl_no or (p and epath and epath == p):
                aid = (
                    entry.get("asset_id")
                    or entry.get("math_asset_id")
                    or entry.get("canva_asset_id")
                    or entry.get("id")
                )
                merged = dict(entry)
                if aid:
                    merged["asset_id"] = str(aid)
                return merged
        return None

    def _math_slide_asset_id(sl_no: int, sl: dict[str, Any]) -> str | None:
        for key in ("math_asset_id", "math_png_asset_id", "formula_asset_id"):
            if sl.get(key):
                return str(sl[key])
        ma = sl.get("math_asset")
        if isinstance(ma, dict):
            aid = ma.get("asset_id") or ma.get("id")
            if aid:
                return str(aid)
        entry = _math_entry_for_slide(sl_no, sl)
        if isinstance(entry, dict) and entry.get("asset_id"):
            return str(entry["asset_id"])
        mp = str(sl.get("math_png_path") or "").strip()
        return _math_map_lookup(
            mp,
            Path(mp).stem if mp else "",
            f"slide_{sl_no}_math",
            f"math_{sl_no}",
            f"formula_{sl_no}",
            f"equation_{sl_no}",
        )

    def _is_math_slide(sl_no: int, sl: dict[str, Any], aid: str | None) -> bool:
        return bool(aid or sl.get("math_png_path") or sl.get("math_latex"))

    def _find_math_slide_for_field(fname: str) -> tuple[int, dict[str, Any], str | None] | None:
        norm = _norm_key(fname)
        target_no: int | None = None
        m = re.match(
            r"^(?:slide|page|section|item)_(\d+)_(?:math(?:_png|_image)?|formula(?:_png|_image)?|equation(?:_png|_image)?|math_block|formula_block)$",
            norm,
        )
        if not m:
            m = re.match(r"^(?:math|formula|equation)(?:_slide)?_(\d+)(?:_png|_image)?$", norm)
        if not m:
            m = re.match(r"^[a-z]+_(\d+)_(?:math|formula|equation)(?:_png|_image)?$", norm)
        if m:
            target_no = int(m.group(1))
        if target_no is not None:
            if target_no not in math_slide_by_no:
                return None
            sl_no, sl = math_slide_by_no[target_no]
            aid = _math_slide_asset_id(sl_no, sl) or _math_map_lookup(norm)
            if not _is_math_slide(sl_no, sl, aid):
                return None
            return (sl_no, sl, aid)
        if re.fullmatch(r"(?:math|formula|equation)(?:_png|_image|_block)?", norm):
            first = next(
                ((no, s) for no, s in math_slide_by_no.values() if _is_math_slide(no, s, _math_slide_asset_id(no, s))),
                None,
            )
            if first:
                sl_no, sl = first
                aid = _math_slide_asset_id(sl_no, sl) or _math_map_lookup(norm)
                return (sl_no, sl, aid)
            return None
        low = fname.strip().lower()
        for no, sl in math_slide_by_no.values():
            mp = str(sl.get("math_png_path") or "").strip()
            if mp and low in {mp.lower(), Path(mp).name.lower(), Path(mp).stem.lower()}:
                aid = _math_slide_asset_id(no, sl) or _math_map_lookup(low)
                return (no, sl, aid)
        return None

    data: dict[str, dict[str, Any]] = {}
    filled: list[str] = []
    unfilled: list[str] = []
    placeholder_risk: list[str] = []
    warnings: list[str] = []

    schema_names = {f["name"] for f in fields}
    # Warn on unknown explicit map keys
    unknown_fields = [k for k in explicit_map.keys() if k not in schema_names]

    def _auto_lookup_text(fname: str) -> tuple[str | None, str]:
        raw_low = fname.strip().lower()
        norm = re.sub(r"[^a-z0-9]+", "_", raw_low).strip("_")
        # Exact meta names
        direct_meta = {
            "title": "title", "deck_title": "title", "presentation_title": "title",
            "cover_title": "title", "main_title": "title", "headline": "title",
            "subtitle": "subtitle", "tagline": "subtitle", "deck_subtitle": "subtitle",
            "cover_subtitle": "subtitle",
            "presenter": "presenter", "author": "presenter", "presented_by": "presenter", "speaker": "presenter",
            "organization": "organization", "company": "organization", "company_name": "organization",
            "date": "date_stamp", "date_stamp": "date_stamp", "presented_date": "date_stamp",
            "confidential": "confidential_label", "confidential_label": "confidential_label",
        }
        if norm in direct_meta:
            val = meta.get(direct_meta[norm])
            if val:
                return str(val), f"meta.{direct_meta[norm]}"
        if norm in {"overview", "summary", "executive_summary", "description", "deck_summary"}:
            val = meta.get("subtitle") or (slides[0].get("subtitle") if slides else "")
            if val:
                return str(val), "meta.subtitle"
        if norm in {"notes", "speaker_notes", "closing_notes", "thank_you"}:
            val = slides[-1].get("speaker_notes") if slides else ""
            if val:
                return str(val), "slides[-1].speaker_notes"

        # Pattern: slide_<N>_<field> or section_<N>_<field> or step_<N>_<field>
        m = re.match(r"^(?:slide|section|page|item|step)_(\d+)_(.+)$", norm)
        if m:
            idx = int(m.group(1)) - 1
            sub = m.group(2)
            if 0 <= idx < len(slides):
                sl = slides[idx]
                if sub in {"title", "heading", "header"}:
                    val = sl.get("title")
                    if val:
                        return str(val), f"slides[{idx}].title"
                if sub in {"subtitle", "subheading", "tagline"}:
                    val = sl.get("subtitle")
                    if val:
                        return str(val), f"slides[{idx}].subtitle"
                if sub in {"body", "text", "bullets", "points", "content", "description"}:
                    val = _slide_bullets_text(sl) or sl.get("subtitle") or sl.get("title")
                    if val:
                        return str(val), f"slides[{idx}].bullets"
                if sub == "callout":
                    val = sl.get("callout")
                    if val:
                        return str(val), f"slides[{idx}].callout"
                if sub in {"notes", "speaker_notes"}:
                    val = sl.get("speaker_notes")
                    if val:
                        return str(val), f"slides[{idx}].speaker_notes"
                if sub in {"source", "citation", "source_citation"}:
                    val = sl.get("source_citation")
                    if val:
                        return str(val), f"slides[{idx}].source_citation"
                if sub in {"metric", "value", "hero_value"} and isinstance(sl.get("hero_metric"), dict):
                    val = sl["hero_metric"].get("value")
                    if val:
                        return str(val), f"slides[{idx}].hero_metric.value"
                if sub in {"metric_label", "hero_label", "label"} and isinstance(sl.get("hero_metric"), dict):
                    val = sl["hero_metric"].get("label")
                    if val:
                        return str(val), f"slides[{idx}].hero_metric.label"

        # Pattern: <keyword>_<N>_<field> (e.g. problem_1_title, solution_1_body)
        m2 = re.match(r"^[a-z]+_(\d+)_(title|heading|body|text|bullets|subtitle|callout)$", norm)
        if m2:
            idx = int(m2.group(1)) - 1
            sub = m2.group(2)
            if 0 <= idx < len(slides):
                sl = slides[idx]
                if sub in {"title", "heading"} and sl.get("title"):
                    return str(sl["title"]), f"slides[{idx}].title"
                if sub in {"body", "text", "bullets"}:
                    val = _slide_bullets_text(sl) or sl.get("subtitle")
                    if val:
                        return str(val), f"slides[{idx}].bullets"
                if sub == "subtitle" and sl.get("subtitle"):
                    return str(sl["subtitle"]), f"slides[{idx}].subtitle"
                if sub == "callout" and sl.get("callout"):
                    return str(sl["callout"]), f"slides[{idx}].callout"

        # KPI pattern: kpi_1_value / kpi_1_label
        mk = re.match(r"^(?:kpi|metric|stat)_(\d+)_(value|label|delta)$", norm)
        if mk:
            idx = int(mk.group(1)) - 1
            sub = mk.group(2)
            # Look into hero_metric first, then slides
            metrics: list[dict[str, Any]] = []
            for sl in slides:
                if isinstance(sl.get("hero_metric"), dict):
                    metrics.append(sl["hero_metric"])
                for m_item in (sl.get("metrics") or []):
                    if isinstance(m_item, dict):
                        metrics.append(m_item)
            if 0 <= idx < len(metrics) and metrics[idx].get(sub):
                return str(metrics[idx][sub]), f"metrics[{idx}].{sub}"
            if sub == "label" and 0 <= idx < len(slides) and slides[idx].get("title"):
                return str(slides[idx]["title"]), f"slides[{idx}].title"

        # Whole deck text fallback for body/summary fields if single-slide
        if norm in {"body", "main_text", "content"} and len(slides) == 1:
            val = _slide_bullets_text(slides[0]) or all_slides_text
            if val:
                return str(val), "slides[0].bullets"
        return None, ""

    for f in fields:
        fname = f["name"]
        ftype = _normalize_field_type(f["type"])

        # 1) Explicit field_map takes priority (user-defined or exact field schema map)
        if fname in explicit_map or fname.lower() in {k.lower() for k in explicit_map}:
            ev_key = fname if fname in explicit_map else next(k for k in explicit_map if k.lower() == fname.lower())
            ev = explicit_map[ev_key]
            if isinstance(ev, dict):
                if ev.get("type") == ftype or (ev.get("type") in {"image", "video"} and ftype in {"image", "video"}):
                    data[fname] = ev
                    filled.append(fname)
                    continue

        # 2) Type-specific handling
        if ftype == "chart":
            # Choose chart by index in field name if present, else first unused chart
            mch = re.search(r"(\d+)", fname)
            cand_chart = None
            if mch:
                ci = int(mch.group(1)) - 1
                if 0 <= ci < len(charts):
                    cand_chart = charts[ci]
            if cand_chart is None and charts:
                # pick first chart not yet assigned
                used_charts = {d.get("chart_data", {}).get("_idx") for d in data.values()}  # noqa: F841
                cand_chart = charts[0]
            if cand_chart is not None:
                cdata, cwarns = _chart_to_canva_data(cand_chart)
                if cdata:
                    data[fname] = {"type": "chart", "chart_data": cdata}
                    filled.append(fname)
                    warnings.extend(cwarns)
                    continue
                else:
                    warnings.extend(cwarns)
            unfilled.append(fname)
            continue

        if ftype in {"image", "video"}:
            asset_id = None
            url_prefill_warned = False
            if fname in asset_map:
                asset_id = asset_map[fname]
            elif fname in explicit_map:
                ev = explicit_map[fname]
                if isinstance(ev, str) and not ev.startswith(("http://", "https://")):
                    asset_id = ev
                elif isinstance(ev, dict) and ev.get("asset_id"):
                    asset_id = str(ev["asset_id"])
                elif isinstance(ev, str) and ev.startswith(("http://", "https://")):
                    warnings.append(
                        f"Field '{fname}' received URL instead of asset_id; upload via upload-asset-from-url first."
                    )
                    url_prefill_warned = True
            if not asset_id:
                direct_aid = _math_direct_field_asset(fname)
                if direct_aid:
                    asset_id = direct_aid
            math_match = None
            if not asset_id:
                math_match = _find_math_slide_for_field(fname)
                if math_match and math_match[2]:
                    asset_id = math_match[2]
            if asset_id:
                # Slide schema note: video placeholder may report as image; use explicit field_map type if supplied
                val_type = ftype
                if fname in explicit_map and isinstance(explicit_map[fname], dict):
                    val_type = _normalize_field_type(explicit_map[fname].get("type") or ftype)
                data[fname] = {"type": val_type, "asset_id": asset_id}
                filled.append(fname)
            else:
                if math_match and not url_prefill_warned:
                    sl_no, sl, _aid = math_match
                    mpath = sl.get("math_png_path") or "(pending formula image)"
                    warnings.append(
                        f"Field '{fname}' targets rendered formula image on slide {sl_no} ('{mpath}') "
                        "but no Canva asset_id was provided; upload the PNG via create-upload-url + "
                        "upload-asset-from-url (or set math_asset_map / slide math_asset_id) first."
                    )
                unfilled.append(fname)
            continue

        # ftype == "text"
        if fname in explicit_map and isinstance(explicit_map[fname], str) and explicit_map[fname].strip():
            data[fname] = {"type": "text", "text": explicit_map[fname].strip()}
            filled.append(fname)
            continue

        val, _src = _auto_lookup_text(fname)
        if val and val.strip():
            if PLACEHOLDER_PATTERNS[0].search(val) and final:
                warnings.append(f"Field '{fname}' contains unresolved placeholder in final build.")
                unfilled.append(fname)
                continue
            data[fname] = {"type": "text", "text": val.strip()}
            filled.append(fname)
        else:
            unfilled.append(fname)

    for uf in unfilled:
        if any(cue in uf.lower() for cue in CANVA_PLACEHOLDER_RISK_CUES):
            placeholder_risk.append(uf)

    return data, filled, unfilled, placeholder_risk, unknown_fields, warnings


def build_autofill_payload(
    slide_spec: dict[str, Any],
    dataset_schema: Any,
    brand_template_id: str | None = None,
    design_id: str | None = None,
    title: str | None = None,
    field_map: dict[str, Any] | None = None,
    allow_update_in_place: bool = False,
    final: bool = False,
    math_out_dir: str | Path | None = None,
    render_math: bool = True,
) -> dict[str, Any]:
    """Build payload matching Canva MCP `autofill-design` schema with exact field names."""
    mapped_spec, math_assets, math_warnings = _prepare_spec_for_canva(
        slide_spec, render_math=render_math, math_out_dir=math_out_dir
    )
    slide_spec = mapped_spec
    warnings, errors = _validate_spec_for_payload(slide_spec, final=final)
    warnings = list(math_warnings) + warnings
    if math_assets and not render_math:
        warnings.insert(0, "Math rendering disabled (--no-math-render); formula PNG paths were planned but not written to disk.")
    if final and any("failed to render formula PNG" in w for w in math_warnings):
        errors.append("One or more slide formulas failed to render to math_png_path; fix before final Canva generation.")
    fields = _extract_dataset_fields(dataset_schema)

    if not brand_template_id and not design_id:
        errors.append("autofill-design requires exactly one of brand_template_id or design_id.")
    if brand_template_id and design_id:
        errors.append("Provide either brand_template_id or design_id, not both.")

    if not fields:
        warnings.append("Dataset schema is empty — template has no fillable fields; cannot autofill.")
        return {
            "mode": "autofill-design",
            "can_autofill": False,
            "payload": {},
            "math_assets": math_assets,
            "filled_fields": [],
            "unfilled_fields": [],
            "placeholder_risk_fields": [],
            "unknown_fields": [],
            "warnings": warnings,
            "errors": errors,
            "checks": {"dataset_fields_count": 0, "filled_count": 0, "math_asset_count": len(math_assets)},
        }

    data, filled, unfilled, placeholder_risk, unknown_fields, map_warns = _resolve_fields_from_spec(
        slide_spec, fields, field_map, final=final
    )
    warnings.extend(map_warns)
    if unknown_fields:
        warnings.append(f"Ignored unknown field_map keys not in template schema: {unknown_fields}")
    if placeholder_risk:
        warnings.append(
            f"Unfilled key fields may keep template placeholder text: {placeholder_risk}"
        )

    meta = dict(slide_spec.get("meta") or {})
    deck_title = title or meta.get("title") or (slide_spec.get("slides") or [{}])[0].get("title") or "Anti-Slop Deck"
    user_intent = f"Populate Canva template with verified slide_spec content for '{deck_title}'"
    if len(user_intent) > 255:
        user_intent = user_intent[:252] + "..."

    payload: dict[str, Any] = {
        "data": data,
        "title": str(deck_title),
        "user_intent": user_intent,
    }
    if brand_template_id:
        payload["brand_template_id"] = str(brand_template_id)
    elif design_id:
        payload["design_id"] = str(design_id)
        if allow_update_in_place:
            payload["update_in_place"] = True

    return {
        "mode": "autofill-design",
        "can_autofill": bool(data),
        "payload": payload,
        "math_assets": math_assets,
        "filled_fields": filled,
        "unfilled_fields": unfilled,
        "placeholder_risk_fields": placeholder_risk,
        "unknown_fields": unknown_fields,
        "warnings": warnings,
        "errors": errors,
        "checks": {
            "dataset_fields_count": len(fields),
            "filled_count": len(filled),
            "unfilled_count": len(unfilled),
            "unknown_fields_count": len(unknown_fields),
            "math_asset_count": len(math_assets),
        },
    }


# ---------------------------------------------------------------------------
# 3. Canva post-generation verifier (SLIDE-CANVA-01..04)
# ---------------------------------------------------------------------------

def _collect_strings_from_page(obj: Any, out: list[str]) -> None:
    TEXT_KEYS = {
        "text", "content", "body", "title", "subtitle", "heading", "caption",
        "label", "value", "rich_text", "plain_text", "paragraph", "paragraphs",
        "bullets", "cells", "notes", "speaker_notes", "quote", "description",
    }
    SKIP_KEYS = {
        "id", "page_id", "locator_id", "element_id", "design_id", "template_id",
        "transaction_id", "font", "font_family", "font_size", "color", "fill",
        "stroke", "type", "kind", "role", "namespace", "url", "href", "mime_type",
        "thumbnail_url", "edit_url", "view_url",
    }
    if isinstance(obj, str):
        if obj.strip():
            out.append(obj.strip())
        return
    if isinstance(obj, list):
        for it in obj:
            _collect_strings_from_page(it, out)
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            if kl in SKIP_KEYS:
                continue
            if kl in TEXT_KEYS:
                _collect_strings_from_page(v, out)
            elif isinstance(v, (dict, list)):
                _collect_strings_from_page(v, out)


def _split_design_content_pages(design_content: str, page_count: int | None) -> list[str]:
    """Split concatenated Canva read-design `design_content` into page texts using 0X/YY footers."""
    text = str(design_content or "").strip()
    if not text:
        return []
    if isinstance(page_count, int) and page_count > 1:
        total_str = f"{page_count:02d}"
        matches = list(re.finditer(rf"(?m)^(?:[^\n]{{0,60}}[ \u3000]+)?0[1-9]/{total_str}$", text))
        if len(matches) == page_count:
            pages: list[str] = []
            prev = 0
            for m in matches:
                pages.append(text[prev:m.end()].strip())
                prev = m.end()
            if prev < len(text) and text[prev:].strip():
                pages[-1] = pages[-1] + "\n" + text[prev:].strip()
            return pages
    return [text]


def _parse_canva_read(canva_read: Any) -> dict[str, Any]:
    """Parse flexible read-design JSON shapes (including MCP design_metadata/design_content) into pages + metadata."""
    design_id = None
    design_url = None
    pages: list[str] = []

    if isinstance(canva_read, dict):
        root = canva_read
        if isinstance(root.get("data"), (dict, list)):
            root = root["data"]

        design_block = root.get("design") if isinstance(root, dict) and isinstance(root.get("design"), dict) else {}
        meta_block = root.get("design_metadata") if isinstance(root, dict) and isinstance(root.get("design_metadata"), dict) else {}
        design_id = (root.get("design_id") if isinstance(root, dict) else None) or meta_block.get("id") or design_block.get("id")
        urls_block = meta_block.get("urls") if isinstance(meta_block.get("urls"), dict) else {}
        links = root.get("links") if isinstance(root, dict) and isinstance(root.get("links"), dict) else {}
        root_url = (root.get("url") or root.get("edit_url") or root.get("view_url")) if isinstance(root, dict) else None
        design_url = (
            root_url
            or urls_block.get("edit_url")
            or urls_block.get("view_url")
            or links.get("edit_url")
            or links.get("view_url")
        )
        if isinstance(root, dict) and isinstance(root.get("design"), dict):
            d = root["design"]
            if not design_id:
                design_id = d.get("id")
            if not design_url:
                design_url = d.get("url") or d.get("edit_url") or d.get("view_url")
            root = d

        raw_pages = None
        if isinstance(root, dict):
            for k in ("pages", "design_pages", "slides", "items"):
                if isinstance(root.get(k), list):
                    raw_pages = root[k]
                    break
        if isinstance(root, list):
            raw_pages = root

        if raw_pages is not None:
            for pg in raw_pages:
                strs: list[str] = []
                if isinstance(pg, str):
                    strs.append(pg.strip())
                else:
                    _collect_strings_from_page(pg, strs)
                pages.append("\n".join(strs))
        elif isinstance(canva_read, dict) and isinstance(canva_read.get("design_content"), str):
            page_count = meta_block.get("page_count")
            if not page_count and isinstance(root, dict) and isinstance(root.get("page_metadata"), list):
                page_count = len(root["page_metadata"])
            pages = _split_design_content_pages(canva_read["design_content"], page_count)
        elif isinstance(root, dict) and isinstance(root.get("texts"), list):
            pages.append("\n".join(str(x) for x in root["texts"] if str(x).strip()))
        elif isinstance(canva_read, dict):
            strs = []
            _collect_strings_from_page(canva_read, strs)
            if strs:
                pages.append("\n".join(strs))

    return {
        "design_id": str(design_id) if design_id else None,
        "design_url": str(design_url) if design_url else None,
        "pages": pages,
        "all_text": "\n".join(pages),
    }

def _visible_slide_text(sl: dict[str, Any]) -> str:
    parts: list[str] = []
    # math_latex is provenance once a rendered math_png_path is attached;
    # formulas are inserted as images, not editable text.
    keys = ["title", "subtitle", "callout", "code_block", "source_citation"]
    if sl.get("math_latex") and not sl.get("math_png_path"):
        keys.append("math_latex")
    for k in keys:
        if sl.get(k):
            parts.append(str(sl[k]))
    for b in sl.get("bullets") or []:
        parts.append(str(b))
    hm = sl.get("hero_metric")
    if isinstance(hm, dict):
        parts.extend(str(hm.get(k, "")) for k in ("value", "label") if hm.get(k))
    q = sl.get("quote")
    if isinstance(q, dict):
        parts.extend(str(q.get(k, "")) for k in ("text", "author") if q.get(k))
    tbl = sl.get("table")
    if isinstance(tbl, dict):
        parts.extend(str(h) for h in (tbl.get("headers") or []))
        for row in tbl.get("rows") or []:
            parts.extend(str(c) for c in row)
    ch = sl.get("chart")
    if isinstance(ch, dict):
        for k in ("labels", "categories", "x_labels", "values"):
            vals = ch.get(k)
            if isinstance(vals, list):
                parts.extend(str(v) for v in vals)
        for s in (ch.get("series") or []):
            if isinstance(s, dict):
                parts.extend(str(v) for v in (s.get("values") or []))
    return "\n".join(parts)


def _extract_number_tokens(text: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for m in NUM_RE.finditer(text or ""):
        raw = m.group(1)
        has_pct = bool(m.group(2))
        val = _parse_num(raw)
        if val is None:
            continue
        out.append({
            "raw": raw,
            "value": val,
            "percent": has_pct,
            "cands": _number_candidates(raw, has_percent=has_pct),
            "token": m.group(0).strip(),
        })
    return out


def _is_significant_number(item: dict[str, Any], source_text: str, start: int) -> bool:
    raw = item["raw"]
    val = abs(float(item["value"]))
    if item["percent"]:
        return True
    if "," in raw or "." in raw:
        # Keep decimals and thousand-formatted numbers; skip plain small integers like 1, 2, 3
        if val >= 10 or "." in raw or "," in raw:
            return True
    if 1900 <= val <= 2100:
        return True
    if val >= 10:
        return True
    # Small numbers 1..9: significant only if adjacent to currency/unit cues
    window = source_text[max(0, start - 8): min(len(source_text), start + len(raw) + 12)].lower()
    if re.search(r"(vnd|vnđ|usd|eur|jpy|đ|%|triệu|tỷ|nghìn|ms|gb|tb|x|×|bước|step)", window):
        return True
    return False


def _extract_significant_from_spec(slide_spec: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, sl in enumerate(slide_spec.get("slides") or [], start=1):
        if not isinstance(sl, dict):
            continue
        txt = _visible_slide_text(sl)
        for m in NUM_RE.finditer(txt):
            raw = m.group(1)
            has_pct = bool(m.group(2))
            val = _parse_num(raw)
            if val is None:
                continue
            item = {
                "raw": raw,
                "value": val,
                "percent": has_pct,
                "cands": _number_candidates(raw, has_percent=has_pct),
            }
            if not _is_significant_number(item, txt, m.start()):
                continue
            out.append({
                "slide": idx,
                "raw": raw,
                "value": val,
                "percent": has_pct,
                "cands": item["cands"],
                "context": txt[max(0, m.start() - 20): min(len(txt), m.end() + 20)].strip(),
            })
    return out


def _load_banned_phrases() -> list[str]:
    rules = _load_yaml(GLOBAL_RULES_PATH)
    phrases: list[str] = []
    for _lang, items in (rules.get("banned_phrases") or {}).items():
        if isinstance(items, list):
            for p in items:
                if str(p).strip():
                    phrases.append(str(p).strip())
    return phrases


def _load_style_anti_rules(style_id: str | None) -> dict[str, Any]:
    af = _load_yaml(AF_RULES_PATH)
    arch_rules = (af.get("canva_verification_rules") or {})
    defaults = {
        "require_citation": False,
        "require_speaker_notes": False,
        "max_emoji_per_slide": 0,
    }
    defaults.update(arch_rules.get("defaults") or {})
    if style_id:
        p = SKILL_DIR / "styles" / f"{style_id}.yaml"
        if p.exists():
            st = _load_yaml(p)
            defaults["require_citation"] = bool(st.get("require_citation", defaults["require_citation"]))
            defaults["require_speaker_notes"] = bool(st.get("require_speaker_notes", defaults["require_speaker_notes"]))
    return defaults


def verify_canva_design(
    slide_spec: dict[str, Any],
    canva_read: Any,
    source_path: str | Path | None = None,
    evidence_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Audit a Canva read-design snapshot against slide_spec/source for anti-slop violations."""
    style_id = str(slide_spec.get("style_id") or (slide_spec.get("template") or {}).get("style_id") or "standard-clean")
    rules = _load_style_anti_rules(style_id)
    math_mapping = fm.map_slide_spec_math(
        slide_spec,
        render=False,
        detect_inline=True,
        color=_spec_math_color(slide_spec),
    )
    mapped_spec = math_mapping["spec"]
    math_assets = [a for a in (math_mapping.get("math_assets") or []) if isinstance(a, dict)]
    parsed = _parse_canva_read(canva_read)
    pages: list[str] = parsed["pages"]
    all_text = parsed["all_text"]
    all_norm = _norm_text(all_text)
    all_asc = _strip_accents(all_text)
    all_nospace = re.sub(r"\s+", "", all_text)

    canva_nums = _extract_number_tokens(all_text)
    canva_num_cands: set[str] = set()
    for item in canva_nums:
        canva_num_cands |= item["cands"]
        if item["percent"]:
            canva_num_cands.add(f"{item['raw'].strip()}{{PCT}}")
            canva_num_cands.add(f"{item['raw'].strip()}%")

    # Collect source/evidence text (for extra-number provenance check)
    source_text = ""
    evidence_state = "OBSERVED"
    if source_path and Path(source_path).exists():
        source_text += "\n" + Path(source_path).read_text(encoding="utf-8", errors="ignore")
    if evidence_dir:
        ep = Path(evidence_dir)
        if ep.exists():
            if ep.is_file():
                source_text += "\n" + ep.read_text(encoding="utf-8", errors="ignore")
            else:
                for f in ep.rglob("*"):
                    if f.is_file() and f.suffix.lower() in {".md", ".txt", ".csv", ".json", ".yaml", ".yml"}:
                        try:
                            source_text += "\n" + f.read_text(encoding="utf-8", errors="ignore")
                        except Exception:
                            pass
            evidence_state = "VERIFIED"
        else:
            evidence_state = "UNVERIFIED"

    findings: list[dict[str, Any]] = []

    def _add(rule_id: str, category: str, severity: str, layer: str, location: str, message: str, suggested_fix: str = "") -> None:
        f: dict[str, Any] = {
            "rule_id": rule_id,
            "category": category,
            "severity": severity,
            "layer": layer,
            "location": location,
            "message": message,
        }
        if suggested_fix:
            f["suggested_fix"] = suggested_fix
        findings.append(f)

    # --- SLIDE-CANVA-01: significant numbers missing or altered ---
    spec_numbers = _extract_significant_from_spec(mapped_spec)
    missing_numbers: list[dict[str, Any]] = []
    for item in spec_numbers:
        # Check match against Canva number candidates or direct pattern with % normalization
        matched = bool(item["cands"] & canva_num_cands)
        if not matched:
            # Try matching percent variants without spaces e.g. "25%" / "25 %"
            raw_clean = re.sub(r"\s+", "", item["raw"])
            if item["percent"]:
                pats = [f"{raw_clean}%", f"{raw_clean}％"]
                matched = any(p in all_nospace for p in pats) or any(
                    any(re.sub(r"\s+", "", c) in all_nospace for c in item["cands"] if not c.endswith("%"))
                    and "%" in all_nospace
                    for _ in [0]
                )
            elif raw_clean in all_nospace:
                matched = True
        if not matched:
            missing_numbers.append(item)

    if missing_numbers:
        by_slide: dict[int, list[str]] = {}
        for item in missing_numbers:
            by_slide.setdefault(int(item["slide"]), []).append(item["raw"])
        for sl_idx, raws in sorted(by_slide.items()):
            _add(
                "SLIDE-CANVA-01",
                "fact",
                "CRITICAL",
                "hard_gate",
                f"canva page {sl_idx}",
                f"Significant number(s) from slide_spec were dropped or altered in Canva design: {', '.join(raws)}",
                "Update the Canva design via read-design(open_transaction=true)+edit-design or regenerate from corrected slide_spec.",
            )

    # --- Extra significant numbers appearing in Canva but absent in spec/source ---
    spec_num_cands: set[str] = set()
    for item in _extract_significant_from_spec(mapped_spec):
        spec_num_cands |= item["cands"]
    # Also include all numbers from spec (even small ones) to avoid flagging normal counts
    all_spec_num_cands: set[str] = set()
    for sl in mapped_spec.get("slides") or []:
        if isinstance(sl, dict):
            for it in _extract_number_tokens(_visible_slide_text(sl)):
                all_spec_num_cands |= it["cands"]
    src_num_cands: set[str] = set()
    if source_text:
        for it in _extract_number_tokens(source_text):
            src_num_cands |= it["cands"]

    # Only flag clearly suspicious extra metrics (percentages, >=100 non-year values)
    for pg_idx, pg_text in enumerate(pages, start=1):
        for it in _extract_number_tokens(pg_text):
            val = abs(float(it["value"]))
            is_year = (1900 <= val <= 2099) and not it["percent"] and ("." not in it["raw"] and "," not in it["raw"])
            if is_year:
                continue
            if it["cands"] & all_spec_num_cands:
                continue
            if src_num_cands and (it["cands"] & src_num_cands):
                continue
            suspicious = it["percent"] or val >= 100
            if suspicious:
                _add(
                    "SLIDE-CANVA-01",
                    "fact",
                    "CRITICAL",
                    "hard_gate",
                    f"canva page {pg_idx}",
                    f"Unsourced/extra metric '{it['token']}' appeared in Canva design but not in slide_spec/source.",
                    "Remove invented metric or add verified evidence and update slide_spec before regenerating.",
                )

    # --- SLIDE-CANVA-02: leftover placeholders ---
    for pat in PLACEHOLDER_PATTERNS:
        for m in pat.finditer(all_text or ""):
            _add(
                "SLIDE-CANVA-02",
                "copy",
                "WARNING",
                "script",
                "canva design text",
                f"Placeholder text remained in Canva design: '{m.group(0)}'",
                "Fill the required field via autofill/edit-design or remove unused placeholder elements.",
            )

    # --- SLIDE-CANVA-03: banned AI phrases + emoji spam ---
    banned_phrases = _load_banned_phrases()
    for phrase in banned_phrases:
        p_low = phrase.lower()
        if ".*" in p_low:
            try:
                if re.search(p_low, all_norm):
                    _add(
                        "SLIDE-CANVA-03",
                        "copy",
                        "WARNING",
                        "script",
                        "canva design text",
                        f"Banned AI phrasing pattern matched: '{phrase}'",
                        "Rewrite in plain, specific wording.",
                    )
            except re.error:
                pass
        else:
            if p_low in all_norm or _strip_accents(p_low) in all_asc:
                _add(
                    "SLIDE-CANVA-03",
                    "copy",
                    "WARNING",
                    "script",
                    "canva design text",
                    f"Banned AI phrase found: '{phrase}'",
                    "Replace cliché phrase with concrete evidence or plain wording.",
                )

    max_emoji = int(rules.get("max_emoji_per_slide", 0))
    for pg_idx, pg_text in enumerate(pages, start=1):
        emojis = EMOJI_RE.findall(pg_text)
        if len(emojis) > max_emoji:
            _add(
                "SLIDE-CANVA-03",
                "copy",
                "WARNING",
                "script",
                f"canva page {pg_idx}",
                f"Emoji count {len(emojis)} exceeds style limit {max_emoji}.",
                "Remove emoji slop; use clean typography/icons if needed.",
            )

    # --- SLIDE-CANVA-04: structural / required fields ---
    spec_slides = [s for s in (mapped_spec.get("slides") or []) if isinstance(s, dict)]
    if pages and len(pages) < len(spec_slides):
        _add(
            "SLIDE-CANVA-04",
            "layout",
            "WARNING",
            "script",
            "canva design pages",
            f"Canva design has {len(pages)} page(s) while slide_spec has {len(spec_slides)} slide(s).",
            "Verify all slide sections were generated or expand template pages.",
        )

    for idx, sl in enumerate(spec_slides, start=1):
        title = str(sl.get("title") or "").strip()
        if title:
            t_asc = _strip_accents(title)
            page_corpus = pages[idx - 1] if idx - 1 < len(pages) else all_text
            if t_asc not in _strip_accents(page_corpus):
                # Try token coverage >= 0.75 for minor wording variation
                toks = [t for t in re.findall(r"[a-z0-9]+", t_asc) if len(t) >= 3]
                c_asc = _strip_accents(page_corpus)
                cov = (sum(1 for t in toks if t in c_asc) / len(toks)) if toks else 1.0
                if cov < 0.75:
                    _add(
                        "SLIDE-CANVA-04",
                        "layout",
                        "WARNING",
                        "script",
                        f"canva page {idx}",
                        f"Slide title may be missing or rewritten in Canva: expected '{title}'.",
                        "Check read-design text on this page and restore original title via edit-design.",
                    )

        citation = str(sl.get("source_citation") or "").strip()
        if rules.get("require_citation") and citation and (sl.get("chart") or sl.get("table")) and not all_text:
            _add(
                "SLIDE-CANVA-04",
                "citation",
                "WARNING",
                "script",
                f"canva page {idx}",
                f"Missing source citation '{citation}' on data slide.",
                "Add source citation text to the page.",
            )

    # --- SLIDE-MATH-02: formulas must be rendered PNG images, never typed formula text ---
    seen_latex: set[str] = set()
    raw_latex_hits: list[str] = []
    for regex in (fm.RAW_LATEX_RE, RAW_LATEX_RE):
        for m in regex.finditer(all_text or ""):
            tok = m.group(0).strip()
            if tok and tok not in seen_latex:
                seen_latex.add(tok)
                raw_latex_hits.append(tok)
    for tok in raw_latex_hits:
        _add(
            "SLIDE-MATH-02",
            "math",
            "CRITICAL",
            "hard_gate",
            "canva design text",
            f"Raw LaTeX formula text remained in Canva design: '{tok}'",
            "Remove typed LaTeX and insert the rendered transparent math PNG asset instead (create-upload-url + upload-asset-from-url, then autofill-design/edit-design).",
        )

    def _compact_formula_text(value: str) -> str:
        s = unicodedata.normalize("NFKC", str(value or ""))
        s = s.replace("−", "-").replace("–", "-").replace("—", "-")
        return re.sub(r"\s+", "", s)

    slide_positions: dict[int, int] = {}
    for pos, sl in enumerate(mapped_spec.get("slides") or [], start=1):
        if not isinstance(sl, dict):
            continue
        try:
            sl_no = int(sl.get("index") or pos)
        except (TypeError, ValueError):
            sl_no = pos
        slide_positions.setdefault(sl_no, pos)
        slide_positions.setdefault(pos, pos)

    strong_glyph_re = re.compile(r"[Σ∑√∫Ĉĉ]|C[\u0302\u0303]")
    for asset in math_assets:
        try:
            sl_no = int(asset.get("slide") or 0)
        except (TypeError, ValueError):
            sl_no = 0
        pos = slide_positions.get(sl_no, sl_no) or sl_no
        page_text = pages[pos - 1] if 1 <= pos <= len(pages) else all_text
        compact_page = _compact_formula_text(page_text)
        candidates: list[str] = []
        for f in asset.get("formulas") or []:
            if isinstance(f, dict) and f.get("original"):
                candidates.append(str(f["original"]))
        if not candidates and asset.get("latex"):
            candidates.extend(str(ln) for ln in str(asset["latex"]).splitlines() if ln.strip())
        seen_originals: set[str] = set()
        slide_flagged = False
        for orig in candidates:
            orig_clean = orig.strip()
            if fm.looks_like_raw_latex(orig_clean):
                # Raw LaTeX already has a dedicated CRITICAL finding above.
                continue
            comp = _compact_formula_text(orig_clean)
            if not comp or len(comp) < 3 or orig_clean in seen_originals:
                continue
            if comp in compact_page:
                seen_originals.add(orig_clean)
                slide_flagged = True
                _add(
                    "SLIDE-MATH-02",
                    "math",
                    "CRITICAL",
                    "hard_gate",
                    f"canva page {pos}",
                    f"Formula text '{orig_clean}' from slide {pos} appears as editable text in Canva instead of the rendered math PNG.",
                    "Replace typed formula text with the uploaded transparent formula PNG asset (math_png_path); keep only prose/explanation as text.",
                )
        if not slide_flagged and strong_glyph_re.search(page_text or ""):
            _add(
                "SLIDE-MATH-02",
                "math",
                "WARNING",
                "script",
                f"canva page {pos}",
                "Possible raw Unicode formula glyphs remained as editable text on a slide that should use a rendered math PNG.",
                "Verify the formula is inserted as an image asset and remove typed formula glyphs from text elements.",
            )

    # Canva read-back supplies audit findings, not an independent judge review.
    score = compute_score(findings)
    hard_gate_failed = bool(score.get("hard_gate_failed"))
    status = "BLOCKED" if hard_gate_failed else ("PASS_WITH_WARNINGS" if findings else "PASS")

    findings_by_rule: dict[str, int] = {}
    for f in findings:
        rid = f["rule_id"]
        findings_by_rule[rid] = findings_by_rule.get(rid, 0) + 1

    target = parsed["design_id"] or parsed["design_url"] or "canva_design"
    report = {
        "skill": "slide-slop",
        "version": "1.0",
        "generated_at": _now_iso(),
        "mode": "GUARD",
        "style_id": style_id,
        "target": str(target),
        "canva_design_id": parsed["design_id"],
        "canva_url": parsed["design_url"],
        "pages_checked": len(pages),
        "spec_slides_count": len(spec_slides),
        "evidence_state": evidence_state,
        "status": status,
        "findings_count": len(findings),
        "findings_by_rule": findings_by_rule,
        "findings": findings,
        "slop_score": score,
        "verdict": score.get("verdict"),
    }
    return report


# ---------------------------------------------------------------------------
# 4. Canva MCP sequence planner
# ---------------------------------------------------------------------------

def plan_canva_sequence(
    selection: dict[str, Any] | None,
    profile: dict[str, Any] | None = None,
    has_canva_mcp: bool = True,
    math_assets: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Produce ordered Canva MCP tool steps (or local fallback steps) for a template selection."""
    sel = selection or {}
    prof = profile or {}
    math_assets = [a for a in (math_assets or []) if isinstance(a, dict)]
    has_math = bool(math_assets)
    server_url = str(
        ((sel.get("canva_hints") or {}).get("mcp_server_url"))
        or "https://mcp.canva.com/mcp"
    )
    if not has_canva_mcp:
        local_steps = [
            {"step": 1, "tool": "local:template_matcher.py", "command": "match-local", "purpose": "Select local archetype/style pack from content profile."},
            {"step": 2, "tool": "local:pptx_adapter.py", "command": "build_pptx", "purpose": "Render editable .pptx with anti-slop defaults (formulas auto-mapped via formula_mapper + render_math_png)."},
            {"step": 3, "tool": "local:html_adapter.py", "command": "render_html", "purpose": "Optional offline HTML preview + speaker_notes (embedded math PNGs)."},
            {"step": 4, "tool": "local:check_anti_fabrication.py", "command": "run_audit", "purpose": "Verify factual integrity and compute Slop Score."},
        ]
        return {
            "canva_available": False,
            "server_url": server_url,
            "strategy": "local_fallback",
            "math_assets": math_assets,
            "reason": "Canva MCP tools not available in current session; falling back to local template matcher + PPTX/HTML adapters.",
            "steps": local_steps,
        }

    steps: list[dict[str, Any]] = []
    selected_source = sel.get("selected_source")
    recommended = sel.get("recommended_action")
    queries = list((sel.get("canva_hints") or {}).get("search_queries") or prof.get("canva_search_queries") or [])
    needs_brand_kit = bool((sel.get("canva_hints") or {}).get("needs_brand_kit") or prof.get("needs_brand_kit"))

    def _add(tool: str, purpose: str, condition: str = "", approve: bool = False) -> None:
        steps.append({
            "step": len(steps) + 1,
            "tool": tool,
            "purpose": purpose,
            "condition": condition,
            "approve_required": approve,
        })

    def _add_math_upload_steps() -> None:
        if not has_math:
            return
        slides_with = ", ".join(str(a.get("slide")) for a in math_assets if a.get("slide") is not None)
        _add(
            "create-upload-url",
            f"Upload {len(math_assets)} rendered formula PNG(s) from math_assets (slides: {slides_with or 'n/a'}) to Canva and capture each returned asset_id; use upload-asset-from-url when a public URL is available.",
            "math_assets non-empty",
        )
        _add(
            "local:canva_bridge.py",
            "Record returned formula asset_ids in slide_spec.math_asset_map (or slide math_asset_id) before building the autofill/create payload.",
            "math_assets non-empty",
        )

    if sel.get("status") == "DISAMBIGUATE":
        _add("ask_user", "Present top Canva/local template candidates and ask user to pick one before creating.", "status == DISAMBIGUATE")
        return {"canva_available": True, "server_url": server_url, "strategy": "canva_first", "math_assets": math_assets, "steps": steps}

    if selected_source == "canva_brand_template" and recommended in {"autofill-design", "create-design-from-brand-template"}:
        _add("get-brand-template-dataset", f"Read exact field schema for template {sel.get('selected_id')}.")
        if recommended == "autofill-design":
            _add("local:canva_bridge.py", "Run `build-payload --mode autofill` to map slide_spec to exact template fields (formulas mapped to math_png_path).")
            _add_math_upload_steps()
            _add("autofill-design", "Merge verified slide content into a new Canva design (never overwrite original).", "data non-empty; approval if bulk/paid", approve=False)
        else:
            _add_math_upload_steps()
            _add("create-design-from-brand-template", f"Create editable blank copy from brand template {sel.get('selected_id')}.")
        _add("read-design", "Read generated design text + thumbnails to verify against source (SLIDE-CANVA + SLIDE-MATH-02).")
        if has_math:
            _add(
                "read-design + edit-design",
                "If template has no formula image field or typed formula text remains, open an editing transaction, insert uploaded formula PNG assets (math_png_path), remove duplicate typed formula text, then re-read.",
                "math_assets non-empty and formula image missing or typed formula text present",
                approve=True,
            )
        _add("local:canva_bridge.py", "Run `verify --spec ... --canva-read ...` and inspect anti-slop findings (including SLIDE-MATH-02).")
        _add(
            "read-design + edit-design",
            "If findings exist, open editing transaction, fix text/data (including replacing typed formulas with uploaded PNG assets), re-verify.",
            "verify status != PASS",
            approve=True,
        )
        _add("get-export-formats + export-design", "Optional export (PDF/PNG/PPTX) when user requests local file.", "user requested export")
        return {"canva_available": True, "server_url": server_url, "strategy": "canva_first", "math_assets": math_assets, "steps": steps}

    if selected_source == "canva_design":
        _add("read-design", f"Inspect selected Canva design {sel.get('selected_id')} as style baseline.")
        _add("local:canva_bridge.py", "Run `build-payload --mode create-design` using selected design ID as reference (formulas mapped to math_png_path).")
        _add_math_upload_steps()
        _add("create-design", "Generate new presentation from brief + outline + references (avoid overwriting original).", "outline ready")
        _add("get-create-design-async-job", "Poll job only if no UI widget is shown; respect polling_policy.wait_seconds.", "no UI widget shown")
        _add("read-design", "Verify generated text/numbers against slide_spec.")
        if has_math:
            _add(
                "read-design + edit-design",
                "Insert uploaded formula PNG assets into generated slides and remove any typed formula text.",
                "math_assets non-empty",
                approve=True,
            )
        _add("local:canva_bridge.py", "Run `verify` on read-design JSON (including SLIDE-MATH-02).")
        return {"canva_available": True, "server_url": server_url, "strategy": "canva_first", "math_assets": math_assets, "steps": steps}

    # Default / NO_MATCH / canva_ai_create path
    if needs_brand_kit or sel.get("status") == "NO_MATCH":
        _add("list-brand-kits", "Discover user's Canva Brand Kits for optional on-brand styling.")
    _add("search-brand-templates", f"Search presentation Brand Templates with queries: {queries}", "dataset='non_empty' preferred for autofill; fallback 'any'")
    _add("search-designs", f"Search existing presentation designs with queries: {queries}", "design_types=['presentation']")
    _add("local:template_matcher.py", "Run `rank-canva` on search results to record .anti-slop/template_selection.json.")
    _add("local:canva_bridge.py", "Run `build-payload --mode create-design` to prepare outline + references (formulas mapped to math_png_path).")
    _add_math_upload_steps()
    _add("create-design", "Generate presentation from brief + outline + brand_kit_id + references (AI layout matching content).", "no matching Brand Template or selected canva_ai_create")
    _add("get-create-design-async-job", "Poll create-design job if no widget shown; obey polling_policy.wait_seconds.", "no UI widget shown")
    _add("read-design", "Read generated design text + thumbnails for content verification.")
    if has_math:
        _add(
            "read-design + edit-design",
            "Insert uploaded formula PNG assets into generated slides and remove any typed formula text.",
            "math_assets non-empty",
            approve=True,
        )
    _add("local:canva_bridge.py", "Run `verify --spec ... --canva-read ...` to audit numbers, placeholders, banned phrases, titles, and SLIDE-MATH-02.")
    _add("read-design + edit-design", "Fix detected slop or altered numbers inside an editing transaction, then re-verify.", "verify findings non-empty", approve=True)
    _add("get-export-formats + export-design", "Export PDF/PNG/PPTX if requested and supported by plan/connector.", "user requested export")
    return {"canva_available": True, "server_url": server_url, "strategy": "canva_first", "math_assets": math_assets, "steps": steps}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Canva payload builder, post-generation verifier & MCP sequence planner.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build-payload", help="Build Canva create-design or autofill-design payload.")
    p_build.add_argument("--spec", required=True, help="Path to slide_spec.json")
    p_build.add_argument("--mode", required=True, choices=["create-design", "autofill"])
    p_build.add_argument("--profile", default="", help="Optional content_profile.json")
    p_build.add_argument("--selection", default="", help="Optional template_selection.json")
    p_build.add_argument("--dataset-schema", default="", help="Required for --mode autofill: JSON from get-brand-template-dataset")
    p_build.add_argument("--brand-template-id", default="")
    p_build.add_argument("--design-id", default="")
    p_build.add_argument("--brand-kit-id", default="")
    p_build.add_argument("--reference-id", action="append", default=[])
    p_build.add_argument("--title", default="")
    p_build.add_argument("--field-map", default="", help="Optional JSON mapping field name -> value")
    p_build.add_argument("--allow-update-in-place", action="store_true")
    p_build.add_argument("--final", action="store_true")
    p_build.add_argument("--math-out-dir", default="", help="Output directory for rendered formula PNGs (default: .anti-slop/math)")
    p_build.add_argument("--no-math-render", action="store_true", help="Plan math PNG paths without rendering files")
    p_build.add_argument("--out", default=".anti-slop/canva_payload.json")

    p_verify = sub.add_parser("verify", help="Audit Canva read-design JSON against slide_spec.")
    p_verify.add_argument("--spec", required=True)
    p_verify.add_argument("--canva-read", required=True)
    p_verify.add_argument("--source", default="")
    p_verify.add_argument("--evidence", default="")
    p_verify.add_argument("--out", default=".anti-slop/canva_verify_report.json")
    p_verify.add_argument("--findings-out", default=".anti-slop/slop_findings.json")
    p_verify.add_argument("--strict", action="store_true")

    p_plan = sub.add_parser("plan-canva-sequence", help="Plan Canva MCP tool call sequence.")
    p_plan.add_argument("--selection", default="")
    p_plan.add_argument("--profile", default="")
    p_plan.add_argument("--no-canva-mcp", action="store_true")
    p_plan.add_argument("--spec", default="", help="Optional slide_spec.json to detect formula assets for upload steps")
    p_plan.add_argument("--out", default="")

    args = parser.parse_args()

    if args.command == "build-payload":
        spec = _read_json(args.spec)
        if not isinstance(spec, dict):
            raise SystemExit(f"Invalid or missing slide_spec: {args.spec}")
        profile = _read_json(args.profile)
        selection = _read_json(args.selection)
        if args.mode == "create-design":
            res = build_create_design_payload(
                spec,
                profile=profile,
                selection=selection,
                brand_kit_id=args.brand_kit_id or None,
                reference_ids=args.reference_id,
                final=args.final,
                math_out_dir=args.math_out_dir or None,
                render_math=not args.no_math_render,
            )
        else:
            dataset = _read_json(args.dataset_schema)
            if dataset is None:
                raise SystemExit("--dataset-schema is required for --mode autofill")
            field_map = _read_json(args.field_map)
            res = build_autofill_payload(
                spec,
                dataset_schema=dataset,
                brand_template_id=args.brand_template_id or None,
                design_id=args.design_id or None,
                title=args.title or None,
                field_map=field_map,
                allow_update_in_place=args.allow_update_in_place,
                final=args.final,
                math_out_dir=args.math_out_dir or None,
                render_math=not args.no_math_render,
            )
        _write_json(args.out, res)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res.get("errors"):
            sys.exit(2)
        return

    if args.command == "verify":
        spec = _read_json(args.spec)
        cri = _read_json(args.canva_read)
        if not isinstance(spec, dict) or cri is None:
            raise SystemExit("Invalid --spec or --canva-read JSON")
        report = verify_canva_design(spec, cri, source_path=args.source or None, evidence_dir=args.evidence or None)
        _write_json(args.out, report)
        slop_findings = {
            "skill": "slide-slop",
            "style_id": report["style_id"],
            "mode": "GUARD",
            "target": report["target"],
            "findings": report["findings"],
        }
        _write_json(args.findings_out, slop_findings)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.strict and report["status"] == "BLOCKED":
            sys.exit(2)
        return

    if args.command == "plan-canva-sequence":
        sel = _read_json(args.selection)
        prof = _read_json(args.profile)
        math_assets = None
        if args.spec:
            spec_for_plan = _read_json(args.spec)
            if isinstance(spec_for_plan, dict):
                math_assets = fm.map_slide_spec_math(
                    spec_for_plan,
                    render=False,
                    detect_inline=True,
                    color=_spec_math_color(spec_for_plan),
                ).get("math_assets") or []
        plan = plan_canva_sequence(sel, prof, has_canva_mcp=not args.no_canva_mcp, math_assets=math_assets)
        _write_json(args.out, plan)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
