"""Style Router (00-style-router) — deterministic style selection before running any skill."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "contracts" / "style_registry.yaml"


def load_registry() -> dict[str, Any]:
    return yaml.safe_load(REGISTRY_PATH.read_text(encoding="utf-8"))


def route_request(request: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    reg = registry or load_registry()
    output_type = request.get("output_type", "slide")
    if output_type not in reg["styles"]:
        return {
            "status": "NEEDS_INPUT",
            "reason": f"Output '{output_type}' chưa có trong style_registry.yaml.",
            "available_outputs": list(reg["styles"].keys()),
        }

    bucket = reg["styles"][output_type]
    packs: dict[str, Any] = bucket["packs"]
    explicit = request.get("style_id", "auto")
    if explicit and explicit != "auto":
        if explicit in packs:
            pack = packs[explicit]
            return {
                "status": "ROUTED",
                "resolved_mode": request.get("mode", "GUARD"),
                "resolved_output": output_type,
                "resolved_style_id": explicit,
                "confidence": 1.0,
                "decision_reason": [f"Explicit style_id={explicit}"],
                "skill_entry": pack["skill"],
                "style_file": pack["style_file"],
                "fallback_style": bucket["fallback"],
            }
        return {
            "status": "NEEDS_INPUT",
            "reason": f"style_id '{explicit}' không tồn tại cho output '{output_type}'.",
            "candidates": list(packs.keys()),
        }

    text = f"{request.get('style_hint', '')} {request.get('audience', '')} {request.get('brief', '')}".lower()
    lang = (request.get("language") or "vi").lower()

    scored: list[tuple[float, str, list[str]]] = []
    for style_id, pack in packs.items():
        score = 0.0
        reasons: list[str] = []

        if lang in [l.lower() for l in pack.get("languages", [])]:
            score += 0.25
            reasons.append(f"language={lang} (+0.25)")

        matched_triggers = [t for t in pack.get("triggers", []) if t.lower() in text]
        if matched_triggers:
            boost = min(0.75, 0.50 + 0.12 * (len(matched_triggers) - 1))
            score += boost
            reasons.append(f"triggers={matched_triggers} (+{boost:.2f})")

        matched_anti = [t for t in pack.get("anti_triggers", []) if t.lower() in text]
        if matched_anti:
            score -= 0.50
            reasons.append(f"anti_triggers={matched_anti} (-0.50)")

        scored.append((round(max(0.0, min(1.0, score)), 2), style_id, reasons))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_score, top_id, top_reasons = scored[0]
    second_score = scored[1][0] if len(scored) > 1 else 0.0

    threshold = float(reg.get("confidence_threshold", 0.70))
    margin = float(reg.get("min_margin", 0.15))

    if top_score >= threshold and (top_score - second_score) >= margin:
        pack = packs[top_id]
        return {
            "status": "ROUTED",
            "resolved_mode": request.get("mode", "GUARD"),
            "resolved_output": output_type,
            "resolved_style_id": top_id,
            "confidence": top_score,
            "decision_reason": top_reasons,
            "skill_entry": pack["skill"],
            "style_file": pack["style_file"],
            "fallback_style": bucket["fallback"],
        }

    candidates = [
        {"style_id": sid, "score": sc, "description": packs[sid]["description"]}
        for sc, sid, _ in scored[:3]
    ]
    return {
        "status": "DISAMBIGUATE",
        "resolved_mode": request.get("mode", "GUARD"),
        "resolved_output": output_type,
        "confidence": top_score,
        "question": "Yêu cầu chưa rõ phong cách — bạn chọn 1 trong các style sau:",
        "candidates": candidates,
        "fallback_style": bucket["fallback"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Route an anti-slop-kit request to the right style pack.")
    parser.add_argument("--output", default="slide")
    parser.add_argument("--mode", default="GUARD", choices=["GUARD", "FIX"])
    parser.add_argument("--lang", default="vi")
    parser.add_argument("--style", default="auto")
    parser.add_argument("--hint", default="")
    parser.add_argument("--audience", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    result = route_request({
        "output_type": args.output,
        "mode": args.mode,
        "language": args.lang,
        "style_id": args.style,
        "style_hint": args.hint,
        "audience": args.audience,
    })
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
