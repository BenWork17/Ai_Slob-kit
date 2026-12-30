"""Compute the three-tier Slop Score from findings and a supplied judge review."""

from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from collections.abc import Collection
from pathlib import Path
from typing import Any

SCRIPT_MAX = 65.0
JUDGE_MAX = 35.0
HARD_GATE_CAP = 59
DEFAULT_UNKNOWN_CAP = 15
DEFAULT_CATEGORY_CAPS = {
    "visual": 20,
    "typography": 15,
    "density": 15,
    "copy": 10,
    "citation": 10,
    "layout": 15,
}
_SEVERITIES = ("CRITICAL", "WARNING", "POLISH")
_LAYERS = ("hard_gate", "script", "judge")


def compute_file_sha256(file_path: str | Path) -> str:
    """Hash the exact file bytes; do not silently skip an unreadable target."""
    h = hashlib.sha256()
    with Path(file_path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _nonnegative_number(value: object, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a finite non-negative number")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError(f"{field} must be a finite non-negative number") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{field} must be a finite non-negative number")
    return number


def _normalize_caps(category_caps: dict[str, int] | None) -> dict[str, float]:
    caps = {key: float(value) for key, value in DEFAULT_CATEGORY_CAPS.items()}
    if category_caps is None:
        return caps
    if not isinstance(category_caps, dict):
        raise ValueError("category_caps must map category names to caps")
    for name, cap in category_caps.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("category_caps keys must be non-empty category names")
        caps[name] = _nonnegative_number(cap, f"category_caps[{name!r}]")
    return caps


def _judge_review(
    judge_scores: dict[str, int] | None, expected: Collection[str] | None,
) -> tuple[str, float, list[str]]:
    criteria: set[str] | None = None
    if expected is not None:
        if not isinstance(expected, Collection) or isinstance(expected, (str, bytes, dict)) or not expected:
            raise ValueError("expected_judge_criteria must be a non-empty collection of criterion names")
        if any(not isinstance(name, str) or not name.strip() for name in expected):
            raise ValueError("expected_judge_criteria must contain non-empty names")
        criteria = set(expected)
        if len(criteria) != len(expected):
            raise ValueError("expected_judge_criteria contains a duplicate name")
    if judge_scores is not None and not isinstance(judge_scores, dict):
        raise ValueError("judge_scores must map criterion names to integer scores")

    scores = judge_scores or {}
    for name, value in scores.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("judge_scores keys must be non-empty criterion names")
        if criteria is not None and name not in criteria:
            raise ValueError(f"judge_scores[{name!r}] is not in expected_judge_criteria")
        if type(value) is not int or value not in (0, 1, 2):
            raise ValueError(f"judge_scores[{name!r}] must be an integer 0, 1, or 2")

    missing = sorted(criteria - scores.keys()) if criteria is not None else []
    if not scores:
        return "MISSING", 0.0, missing
    if missing:
        return "INCOMPLETE", 0.0, missing
    return "COMPLETE", sum(scores.values()) / (2 * len(scores)) * JUDGE_MAX, []


def compute_score(
    findings: list[dict[str, Any]],
    judge_scores: dict[str, int] | None = None,
    category_caps: dict[str, int] | None = None,
    target_file: str | Path | None = None,
    *,
    expected_judge_criteria: Collection[str] | None = None,
) -> dict[str, Any]:
    """Apply hard gates, capped script deductions, and an optional judge review.

    An unreviewed or incomplete judge contributes no points, and its numeric
    score is provisional. Callers with a defined rubric should pass its full
    criterion list; callers omitting it are treated as supplying a complete
    rubric only when they explicitly provide a non-empty, valid score map.
    """
    caps = _normalize_caps(category_caps)
    penalties_by_cat: dict[str, float] = defaultdict(float)
    gate_reasons: list[str] = []

    for i, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            raise ValueError(f"finding {i} must be an object")
        sev = f.get("severity", "WARNING")
        layer = f.get("layer", "script")
        cat = f.get("category", "copy")
        label = f"finding {i} ({f.get('rule_id') or 'UNKNOWN'} at {f.get('location') or 'unknown location'})"
        if sev not in _SEVERITIES:
            raise ValueError(f"{label}: unknown severity {sev!r}")
        if layer not in _LAYERS:
            raise ValueError(f"{label}: unknown layer {layer!r}")
        if not isinstance(cat, str) or not cat.strip():
            raise ValueError(f"{label}: category must be a non-empty name")
        default_penalty = 8 if sev == "WARNING" else 3
        penalty = _nonnegative_number(f.get("penalty", default_penalty), f"{label}.penalty")
        if sev == "CRITICAL" or layer == "hard_gate":
            gate_reasons.append(f"{f.get('rule_id') or 'UNKNOWN'}: {f.get('location') or 'unknown location'}")
        elif layer == "script":
            penalties_by_cat[cat] = _nonnegative_number(
                penalties_by_cat[cat] + penalty, f"total script penalty for category {cat!r}",
            )

    breakdown = {}
    for cat, uncapped in sorted(penalties_by_cat.items()):
        cap = caps.get(cat, DEFAULT_UNKNOWN_CAP)
        breakdown[cat] = {"uncapped": uncapped, "cap": cap, "applied": min(uncapped, cap)}
    total_script_penalty = sum(item["applied"] for item in breakdown.values())
    script_score = max(0.0, SCRIPT_MAX - total_script_penalty)
    judge_status, judge_score, missing_criteria = _judge_review(judge_scores, expected_judge_criteria)

    raw = round(min(100.0, max(0.0, script_score + judge_score)))
    final = min(HARD_GATE_CAP, raw) if gate_reasons else raw
    if gate_reasons:
        verdict = "BLOCKED"
    elif judge_status != "COMPLETE":
        verdict = "PENDING_JUDGE"
    elif final < 60:
        verdict = "BLOCKED"
    elif final < 75:
        verdict = "NEEDS_FIX"
    elif final < 90:
        verdict = "ACCEPTABLE"
    else:
        verdict = "READY"

    result: dict[str, Any] = {
        "final_score": final,
        "raw_score": raw,
        "script_score": round(script_score, 1),
        "judge_score": round(judge_score, 1),
        "judge_status": judge_status,
        "missing_judge_criteria": missing_criteria,
        "score_is_provisional": judge_status != "COMPLETE",
        "script_penalties": breakdown,
        "hard_gate_failed": bool(gate_reasons),
        "gate_reasons": gate_reasons,
        "verdict": verdict,
    }
    if target_file is not None:
        result["target_sha256"] = compute_file_sha256(target_file)
    return result
