"""Automated eval runner for style routing, slide templates, and the score engine."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "evals")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.route_request import route_request  # noqa: E402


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


def test_formula_mapping() -> tuple[int, int]:
    import run_formula_mapping_evals  # noqa: E402
    passed, total, failures = run_formula_mapping_evals.run_all()
    for f in failures:
        print(f"[FAIL] {f}")
    return passed, total


def main() -> None:
    passed, total = test_router()
    print(f"[ROUTER] {passed}/{total} cases passed")
    tpl_passed, tpl_total = test_slide_template()
    print(f"[SLIDE_TEMPLATE] {tpl_passed}/{tpl_total} checks passed")
    fm_passed, fm_total = test_formula_mapping()
    print(f"[FORMULA_MAPPING] {fm_passed}/{fm_total} checks passed")
    score_suite = unittest.defaultTestLoader.discover(str(ROOT / "evals" / "score_cases"))
    score_result = unittest.TextTestRunner(stream=sys.stdout).run(score_suite)
    score_ok = score_result.wasSuccessful()
    print(f"[SCORE_ENGINE] {score_result.testsRun} cases: {'PASS' if score_ok else 'FAIL'}")
    if passed < total or tpl_passed < tpl_total or fm_passed < fm_total or not score_ok:
        sys.exit(1)
    print("[PASS] All Sprint 1 core evals passed.")


if __name__ == "__main__":
    main()
