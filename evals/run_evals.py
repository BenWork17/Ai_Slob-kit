"""Automated eval runner: tests Style Router accuracy + 3-tier Slop Score mutation checks + slide template/Canva evals."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "evals")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.route_request import route_request  # noqa: E402
from core.score_engine import compute_score  # noqa: E402


def test_router() -> tuple[int, int]:
    cases = json.loads((ROOT / "evals" / "router_cases.json").read_text(encoding="utf-8"))
    passed = 0
    for c in cases:
        res = route_request(c["input"])
        ok_status = res["status"] == c["expected_status"]
        ok_style = True if c["expected_style"] is None else res.get("resolved_style_id") == c["expected_style"]
        if ok_status and ok_style:
            passed += 1
        else:
            print(f"[FAIL] {c['id']}: got status={res['status']} style={res.get('resolved_style_id')} | expected {c['expected_status']} / {c['expected_style']}")
    return passed, len(cases)


def test_slide_template() -> tuple[int, int]:
    import run_slide_template_evals  # noqa: E402
    passed, total, failures = run_slide_template_evals.run_all()
    for f in failures:
        print(f"[FAIL] {f}")
    return passed, total


def test_mutation_gate() -> bool:
    clean = compute_score([], judge_scores={"structure": 2, "tone": 2})
    mutated = compute_score(
        [{"rule_id": "SLIDE-FACT-01", "category": "fact", "severity": "CRITICAL", "layer": "hard_gate", "location": "slide 2"}],
        judge_scores={"structure": 2, "tone": 2},
    )
    ok = (clean["final_score"] >= 90 and clean["verdict"] == "READY") and (mutated["final_score"] <= 59 and mutated["verdict"] == "BLOCKED")
    if not ok:
        print(f"[FAIL] Mutation test: clean={clean} mutated={mutated}")
    return ok


def main() -> None:
    passed, total = test_router()
    print(f"[ROUTER] {passed}/{total} cases passed")
    tpl_passed, tpl_total = test_slide_template()
    print(f"[SLIDE_TEMPLATE] {tpl_passed}/{tpl_total} checks passed")
    mut_ok = test_mutation_gate()
    print(f"[MUTATION_GATE] {'PASS' if mut_ok else 'FAIL'}")
    if passed < total or tpl_passed < tpl_total or not mut_ok:
        sys.exit(1)
    print("[PASS] All Sprint 1 core evals passed.")


if __name__ == "__main__":
    main()
