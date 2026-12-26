"""3-tier objective Slop Score engine (Hard Gate <= 59, Script Checks with category caps, Blind Judge 0/1/2)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

DEFAULT_CATEGORY_CAPS = {
    "visual": 20,
    "typography": 15,
    "density": 15,
    "copy": 10,
    "citation": 10,
    "layout": 15,
}


def compute_score(
    findings: list[dict[str, Any]],
    judge_scores: dict[str, int] | None = None,
    category_caps: dict[str, int] | None = None,
) -> dict[str, Any]:
    caps = category_caps or DEFAULT_CATEGORY_CAPS
    penalties_by_cat: dict[str, float] = defaultdict(float)
    has_critical_gate = False
    gate_reasons: list[str] = []

    for f in findings:
        sev = f.get("severity", "WARNING")
        layer = f.get("layer", "script")
        cat = f.get("category", "copy")
        if sev == "CRITICAL" or layer == "hard_gate":
            has_critical_gate = True
            gate_reasons.append(f"{f.get('rule_id')}: {f.get('location')}")
        else:
            default_pen = 8.0 if sev == "WARNING" else 3.0
            penalties_by_cat[cat] += float(f.get("penalty", default_pen))

    total_script_penalty = sum(
        min(val, caps.get(cat, 15)) for cat, val in penalties_by_cat.items()
    )
    script_score = max(0.0, 65.0 - total_script_penalty)

    judge_score = 35.0
    if judge_scores:
        max_possible = 2 * len(judge_scores)
        earned = sum(max(0, min(2, int(v))) for v in judge_scores.values())
        judge_score = (earned / max_possible) * 35.0 if max_possible else 35.0

    raw = round(min(100.0, max(0.0, script_score + judge_score)))
    final = min(59, raw) if has_critical_gate else raw

    if has_critical_gate or final < 60:
        verdict = "BLOCKED"
    elif final < 75:
        verdict = "NEEDS_FIX"
    elif final < 90:
        verdict = "ACCEPTABLE"
    else:
        verdict = "READY"

    return {
        "final_score": final,
        "raw_score": raw,
        "script_score": round(script_score, 1),
        "judge_score": round(judge_score, 1),
        "hard_gate_failed": has_critical_gate,
        "gate_reasons": gate_reasons,
        "verdict": verdict,
    }
