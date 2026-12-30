"""Score supplied slide-review evidence without grading the source's business facts."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.score_engine import JUDGE_MAX, SCRIPT_MAX, compute_file_sha256, compute_score  # noqa: E402
from routed_style_checks import load_review_rules, run_style_checks  # noqa: E402

TEMPLATE_WEIGHTS = {
    "readability": 25,
    "hierarchy": 25,
    "usable_space": 20,
    "layout_fit": 20,
    "brand_consistency": 10,
}
ROUNDS = ("spec", "render")
# Named checks from the shared slide/visual rules, not style-specific quotas.
DESIGN_RULES = {
    "readability": ("SLIDE-FONT-04", "SLIDE-VIS-03"),
    "hierarchy": ("VIS-LAYOUT-03",),
    "usable_space": ("SLIDE-OVER-08", "SLIDE-WORD-05", "VIS-LAYOUT-03"),
    "layout_fit": ("VIS-LAYOUT-03", "VIS-FLOW-04", "VIS-CHART-02"),
    "brand_consistency": ("VIS-LAYOUT-03", "SLIDE-VIS-03"),
}
WEIGHTS_BY_SOURCE = {False: (95, 5), True: (75, 25)}


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text")
    return value.strip()


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    return value


def _items(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list")
    return value


def _band(score: int) -> str:
    return "READY" if score >= 90 else "ACCEPTABLE" if score >= 75 else "NEEDS_FIX" if score >= 60 else "BLOCKED"


def compute_template_score(review: dict[str, Any], *, require_rules: bool = False) -> dict[str, Any]:
    """Score evidence-backed 0–4 ratings. Incomplete reviews get no total."""
    review = _object(review, "template_review")
    unknown = review.keys() - TEMPLATE_WEIGHTS.keys()
    if unknown:
        raise ValueError(f"Unknown template criteria: {', '.join(sorted(unknown))}")
    criteria = {}
    missing = []
    causes: set[str] = set()
    for name, weight in TEMPLATE_WEIGHTS.items():
        if review.get(name) is None:
            missing.append(name)
            continue
        data = _object(review[name], name)
        level = data.get("level")
        if type(level) is not int or not 0 <= level <= 4:
            raise ValueError(f"{name}.level must be an integer from 0 to 4")
        evidence = _text(data.get("evidence"), f"{name}.evidence")
        ids = [_text(x, f"{name}.cause_ids") for x in _items(data.get("cause_ids", []), f"{name}.cause_ids")]
        if level < 4 and not ids:
            raise ValueError(f"{name}.cause_ids must identify the reasons for a reduced level")
        if causes.intersection(ids) or len(ids) != len(set(ids)):
            raise ValueError(f"{name}.cause_ids repeats a template finding")
        causes.update(ids)
        criteria[name] = {"weight": weight, "level": level, "points": weight * level / 4,
                          "evidence": evidence, "cause_ids": ids}
        if require_rules:
            rules = _items(data.get("rule_ids"), f"{name}.rule_ids")
            if not rules or any(rule not in DESIGN_RULES[name] for rule in rules) or len(set(rules)) != len(rules):
                raise ValueError(f"{name}.rule_ids must be unique and refer to applicable shared design rules")
            criteria[name]["rule_ids"] = rules
    total = sum((Decimal(c["weight"]) * c["level"] / 4 for c in criteria.values()), Decimal(0))
    return {"status": "PENDING" if missing else "COMPLETE", "missing_criteria": missing,
            "score": None if missing else int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
            "score_exact": None if missing else float(total), "criteria": criteria}


def score_review(
    review: dict[str, Any], *, render_file: str | Path | None = None,
    source_file: str | Path | None = None, _routed_style: bool = False,
) -> dict[str, Any]:
    """Calculate independent Slop and Template scores from a reviewed evidence ledger.

    No scanning, fact checking, prompt matching, or automatic judge is performed.
    Judge completion is explicit, including a completed review with zero findings.
    """
    review = _object(review, "review")
    prompt = _object(review.get("prompt_review", {"status": "N/A"}), "prompt_review")
    if prompt.get("status") not in ("N/A", "MET", "UNMET"):
        raise ValueError("prompt_review.status must be N/A, MET or UNMET")
    if prompt["status"] != "N/A":
        _text(prompt.get("evidence"), "prompt_review.evidence")
    stages = _object(review.get("rounds"), "rounds")
    if not stages or stages.keys() - set(ROUNDS):
        raise ValueError("rounds must specify spec, render, or both")
    if ("render" in stages) != (render_file is not None):
        raise ValueError("render round and render_file must be provided together")
    template_review = review.get("template_review")
    if template_review is not None and render_file is None:
        raise ValueError("template_review requires a rendered target")
    layout_first = any("design_review" in _object(stage, name) for name, stage in stages.items())
    if layout_first and template_review is not None:
        raise ValueError("For layout-first, provide only the round's design_review; the final Template Score is derived from it")
    source_evidence = review.get("content_source_review")
    if (source_evidence is not None) != (source_file is not None):
        raise ValueError("Source-based weighting requires both source_file and content_source_review")
    if source_file is not None:
        if not (layout_first or _routed_style):
            raise ValueError("A source-based weight requires a design_review or routed style checks")
        if render_file is not None and Path(source_file).samefile(render_file):
            raise ValueError("The reviewed render cannot serve as its own upstream content source")
        source = {"status": "COMPARED", "evidence": _text(source_evidence, "content_source_review"),
                  "sha256": compute_file_sha256(source_file)}
    else:
        source = {"status": "NOT_PROVIDED"}
    design_weight, content_weight = WEIGHTS_BY_SOURCE[source_file is not None]

    issues = []
    ids = set()
    for index, raw in enumerate(_items(review.get("issues"), "issues"), 1):
        f = _object(raw, f"issue {index}")
        finding_id = _text(f.get("id"), f"issue {index}.id")
        if finding_id in ids:
            raise ValueError(f"Repeated finding ID: {finding_id}; list both rounds on one item instead")
        ids.add(finding_id)
        if f.get("scope") != "presentation":
            raise ValueError(f"{finding_id}: only presentation findings can subtract points; use source_notes otherwise")
        for field in ("location", "evidence", "impact", "fix"):
            _text(f.get(field), f"{finding_id}.{field}")
        rounds = _items(f.get("rounds"), f"{finding_id}.rounds")
        if not rounds or any(x not in ROUNDS or x not in stages for x in rounds) or len(set(rounds)) != len(rounds):
            raise ValueError(f"{finding_id}.rounds must name unique declared rounds")
        if f.get("layer") not in ("script", "judge") or f.get("severity") == "CRITICAL":
            raise ValueError(f"{finding_id}: only script/judge deductions, not hard gates, belong to slop-only review")
        # Whole points keep the per-issue ledger and displayed totals exact.
        if type(f.get("penalty")) is not int or not 1 <= f["penalty"] <= 100:
            raise ValueError(f"{finding_id}.penalty must be an explicit integer from 1 to 100")
        if f["layer"] == "script":
            _text(f.get("category"), f"{finding_id}.category")
        issues.append({**f, "id": finding_id})

    notes = [_text(x, "source_notes") for x in _items(review.get("source_notes", []), "source_notes")]
    scores = {}
    for name in ROUNDS:
        if name not in stages:
            continue
        stage = _object(stages[name], name)
        if type(stage.get("judge_complete")) is not bool:
            raise ValueError(f"{name}.judge_complete must explicitly be true or false")
        if name == "spec" and stage.get("provenance") not in ("original", "extracted"):
            raise ValueError("spec.provenance must be original or extracted")
        findings = [f for f in issues if name in f["rounds"]]
        script = [f for f in findings if f["layer"] == "script"]
        judge = [f for f in findings if f["layer"] == "judge"]
        scored = compute_score(script, category_caps=review.get("category_caps"),
                               target_file=render_file if name == "render" else None)
        judge_score = max(0, JUDGE_MAX - sum(f["penalty"] for f in judge)) if stage["judge_complete"] else None
        applied = sum((Decimal(str(x["applied"])) for x in scored["script_penalties"].values()), Decimal(0))
        exact_script = max(Decimal(0), Decimal(str(SCRIPT_MAX)) - applied)
        score = round(exact_script + Decimal(str(judge_score))) if judge_score is not None else None
        scores[name] = {"script_score": scored["script_score"], "judge_score": judge_score, "slop_score": score,
                        "verdict": "PENDING_JUDGE" if score is None else _band(score),
                        "script_penalties": scored["script_penalties"], "issue_ids": [f["id"] for f in findings]}
        if name == "render":
            scores[name]["target_sha256"] = scored["target_sha256"]
        else:
            scores[name]["provenance"] = stage["provenance"]
        if layout_first:
            design = compute_template_score(stage.get("design_review", {}), require_rules=True)
            design_causes = {cause for c in design["criteria"].values() for cause in c["cause_ids"]}
            if design_causes.intersection(f["id"] for f in judge):
                raise ValueError(f"{name}: a design cause cannot also be a content deduction")
            content = Decimal(str(judge_score)) * 100 / Decimal(str(JUDGE_MAX)) if judge_score is not None else None
            combined = None
            if design["score_exact"] is not None and content is not None:
                total = (Decimal(str(design["score_exact"])) * design_weight + content * content_weight) / 100
                combined = int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            scores[name]["layout_first"] = {
                "status": "PENDING" if combined is None else "PROVISIONAL_SPEC" if name == "spec" else "COMPLETE",
                "score": combined, "design": design,
                "design_weight": design_weight, "content_weight": content_weight,
                "content_score": round(float(content), 2) if content is not None else None,
            }
    rendered = scores.get("render", {})
    final_layout = rendered.get("layout_first", {})
    return {"policy": "slide_layout_first_v2" if layout_first else "slide_slop_only_v1",
            "prompt_review": prompt, "content_source": source, "rounds": scores,
            "delivery_score": final_layout.get("score") if layout_first else rendered.get("slop_score"),
            "delivery_slop_score": rendered.get("slop_score"),
            "template": final_layout.get("design") if layout_first else
                compute_template_score(template_review) if template_review is not None else None,
            "issues": issues, "source_notes": notes, "max_points": {"script": SCRIPT_MAX, "judge": JUDGE_MAX}}


def score_routed_review(
    review: dict[str, Any], route: dict[str, Any], *, spec: dict | None = None,
    structure_pptx: Path | None = None, render_file: Path | None = None,
    source_file: Path | None = None, benchmark: bool = False,
    keynote_variant: str | None = None,
) -> dict[str, Any]:
    """Apply routed checks and use measured design deductions in the delivery score."""
    context, rules = load_review_rules(route, spec, benchmark=benchmark, keynote_variant=keynote_variant)
    review = _object(review, "review")
    stages = _object(review.get("rounds"), "rounds")
    if not stages or stages.keys() - set(ROUNDS):
        raise ValueError("rounds must specify spec, render, or both")
    for name, stage in stages.items():
        _object(stage, name)
    if structure_pptx is not None and "spec" not in stages:
        raise ValueError("--structure-pptx requires a spec round marked extracted")
    if structure_pptx is not None and stages["spec"].get("provenance") != "extracted":
        raise ValueError("--structure-pptx is extracted evidence, not the original spec")
    if structure_pptx is not None and structure_pptx.suffix.lower() != ".pptx":
        raise ValueError("--structure-pptx requires a PPTX file")
    if render_file is not None and render_file.suffix.lower() not in (".pptx", ".html", ".htm"):
        raise ValueError("--render requires a reviewed PPTX or HTML output")
    if structure_pptx is not None and render_file is not None and render_file.suffix.lower() == ".pptx" and (
        compute_file_sha256(structure_pptx) != compute_file_sha256(render_file)
    ):
        raise ValueError("Structural audit and rendered PPTX must describe the same file bytes")
    if source_file is not None and structure_pptx is not None and source_file.samefile(structure_pptx):
        raise ValueError("The audited PPTX cannot serve as its own upstream content source")
    checks = {}
    for stage in stages:
        native = structure_pptx if stage == "spec" else render_file if render_file and render_file.suffix.lower() == ".pptx" else None
        checks[stage] = run_style_checks(context, rules, stage=stage,
                                         spec=spec if stage == "spec" or native else None, pptx=native)
    manual = _items(review.get("issues"), "issues")
    auto = [f for report in checks.values() for f in report["findings"]]
    for record in manual:
        f = _object(record, "issue")
        if str(f.get("id", "")).startswith("auto:"):
            raise ValueError("Finding IDs starting with auto: are reserved")
        if f.get("score_scope", "design") not in ("design", "delivery_notes"):
            raise ValueError("score_scope must be design or delivery_notes")
        for check in auto:
            if (f.get("layer") == "script" and f.get("rule_id") == check["rule_id"]
                and check["rounds"][0] in _items(f.get("rounds"), "issue.rounds")
                and f.get("check_id", check["check_id"]) == check["check_id"]):
                raise ValueError(f"Manual issue {f.get('id')!r} overlaps {check['id']}; keep one or name a distinct check_id")
    result = score_review({**review, "issues": manual + auto}, render_file=render_file,
                          source_file=source_file, _routed_style=True)
    result["policy"] = "slide_routed_rules_v1"
    result["style_route"] = context
    result["style_checks"] = checks
    if structure_pptx is not None:
        result["structure_sha256"] = compute_file_sha256(structure_pptx)
    design_weight, content_weight = WEIGHTS_BY_SOURCE[source_file is not None]
    for stage, scored in result["rounds"].items():
        design = [f for f in result["issues"] if stage in f["rounds"] and f["layer"] == "script"
                  and f.get("score_scope", "design") == "design"]
        breakdown = compute_score(design, category_caps=review.get("category_caps"))["script_penalties"]
        deducted = sum((Decimal(str(row["applied"])) for row in breakdown.values()), Decimal(0))
        script = max(Decimal(0), Decimal(str(SCRIPT_MAX)) - deducted)
        judge = scored["judge_score"]
        # A file without an automatic checker (e.g. HTML) may use an explicitly
        # completed manual design rubric, never an unevidenced clean ledger.
        measured = checks[stage]["status"] != "NOT_CHECKED"
        rubric = scored.get("layout_first", {}).get("design", {}).get("score_exact")
        design_ratio = script / Decimal(str(SCRIPT_MAX)) if measured else Decimal(str(rubric)) / 100 if rubric is not None else None
        total = None if design_ratio is None or judge is None else int(
            (design_ratio * design_weight + Decimal(str(judge)) / Decimal(str(JUDGE_MAX)) * content_weight)
            .quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        scored["routed_score"] = {
            "score":total,"design_weight":design_weight,"content_weight":content_weight,
            "design_script_score":float(script) if measured else None,"design_script_penalties":breakdown,
            "status":"PENDING" if total is None else "PROVISIONAL_SPEC" if stage == "spec" else "REVIEWED_RENDER",
        }
    final = result["rounds"].get("render", {}).get("routed_score", {}).get("score")
    result["delivery_score"] = None if benchmark else final
    result["benchmark_score"] = final if benchmark else None
    if benchmark:
        result["benchmark_slop_score"] = result["delivery_slop_score"]
        result["delivery_slop_score"] = None
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", required=True, type=Path, help="JSON evidence ledger")
    parser.add_argument("--routing-plan", required=True, type=Path, help="ROUTED slide plan from core/route_request.py")
    parser.add_argument("--spec", type=Path, help="Original slide_spec.json for checking its style and mapped fields")
    parser.add_argument("--structure-pptx", type=Path, help="Inspect PPTX structurally only, in an extracted spec round")
    parser.add_argument("--benchmark", action="store_true", help="Compare another style without generating a delivery score")
    parser.add_argument("--keynote-variant", choices=("strict", "corporate"), help="Required for Keynote when original spec is absent")
    parser.add_argument("--render", type=Path, help="Exact reviewed PPTX/HTML file; required for a render round")
    parser.add_argument("--source", type=Path, help="Upstream content file actually compared; requires a review note")
    parser.add_argument("--out", type=Path, help="Optional report file; defaults to stdout")
    args = parser.parse_args()
    try:
        data = json.loads(args.review.read_text(encoding="utf-8-sig"))
        if args.source is not None and args.source.samefile(args.review):
            raise ValueError("The review ledger is not an upstream content source")
        route = json.loads(args.routing_plan.read_text(encoding="utf-8-sig"))
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig")) if args.spec else None
        if args.source is not None and any(args.source.samefile(p) for p in (args.spec, args.routing_plan) if p is not None):
            raise ValueError("Routing plan and slide spec are not independent source material")
        score = score_routed_review(data, route, spec=spec, structure_pptx=args.structure_pptx,
                                    render_file=args.render, source_file=args.source, benchmark=args.benchmark,
                                    keynote_variant=args.keynote_variant)
        score["style_route"]["plan_sha256"] = compute_file_sha256(args.routing_plan)
        if args.spec:
            score["style_route"]["spec_sha256"] = compute_file_sha256(args.spec)
        text = json.dumps(score, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.out:
            inputs = [p for p in (args.review, args.routing_plan, args.spec, args.structure_pptx, args.render, args.source) if p is not None]
            if any(args.out.resolve() == p.resolve() or (args.out.exists() and args.out.samefile(p)) for p in inputs):
                raise ValueError("--out must not overwrite the reviewed file or evidence ledger")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            print(text, end="")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
