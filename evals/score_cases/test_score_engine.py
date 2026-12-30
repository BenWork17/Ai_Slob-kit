"""Score contract and offline regression coverage for S1-17."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from core.score_engine import compute_score

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = ROOT / ".anti-slop"
SCRIPTS = ROOT / "skills" / "slide-slop" / "scripts"
RUBRIC = ("tone", "structure")
FULL_JUDGE = {"tone": 2, "structure": 2}

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def _finding(category="copy", severity="WARNING", layer="script", **fields):
    return {
        "rule_id": "SCORE-FIXTURE",
        "category": category,
        "severity": severity,
        "layer": layer,
        "location": "slide 2",
        "message": "Synthetic score regression finding.",
        **fields,
    }


def _temp_case() -> TemporaryDirectory:
    SCRATCH.mkdir(exist_ok=True)
    return TemporaryDirectory(prefix="score-evals-", dir=SCRATCH)


class ScoreContractTests(TestCase):
    def test_golden_pair_separates_clean_from_slop_without_hard_gate(self):
        fixture = json.loads(Path(__file__).with_name("golden_pair.json").read_text(encoding="utf-8"))
        for name in ("clean", "slop"):
            with self.subTest(name=name):
                case = fixture[name]
                result = compute_score(
                    case["findings"], fixture["judge_scores"],
                    expected_judge_criteria=fixture["expected_judge_criteria"],
                )
                self.assertEqual(result["final_score"], case["expected_score"])
                self.assertEqual(result["verdict"], case["expected_verdict"])
                self.assertFalse(result["hard_gate_failed"])

    def test_hard_gate_accepts_critical_severity_or_hard_gate_layer(self):
        # Parser-independent engine cases: fact and raw-math findings are separate mutations.
        cases = (
            _finding("fact", "CRITICAL", "script", rule_id="SLIDE-FACT-16", penalty=100),
            _finding("math", "WARNING", "hard_gate", rule_id="SCORE-RAW-MATH", penalty=100),
        )
        for finding in cases:
            with self.subTest(rule=finding["rule_id"]):
                score = compute_score([finding], FULL_JUDGE, expected_judge_criteria=RUBRIC)
                self.assertEqual(score["raw_score"], 100)
                self.assertEqual(score["script_score"], 65)
                self.assertEqual(score["script_penalties"], {})
                self.assertEqual(score["final_score"], 59)
                self.assertTrue(score["hard_gate_failed"])
                self.assertEqual(score["gate_reasons"], [f"{finding['rule_id']}: slide 2"])
                self.assertEqual(score["verdict"], "BLOCKED")

    def test_hard_gate_precedes_missing_judge_and_does_not_raise_raw_score(self):
        findings = [_finding(), _finding("fact", "CRITICAL", "hard_gate")]
        score = compute_score(findings, expected_judge_criteria=RUBRIC)
        self.assertEqual(score["raw_score"], 57)
        self.assertEqual(score["final_score"], 57)
        self.assertEqual(score["judge_status"], "MISSING")
        self.assertEqual(score["verdict"], "BLOCKED")

    def test_defaults_caps_partial_overrides_and_unknown_category(self):
        findings = [
            _finding("visual"), _finding("visual"), _finding("visual"),
            _finding("copy"), _finding("copy", "POLISH"),
            _finding("typography", penalty=99),
            _finding("new-category", penalty=19.5),
            _finding("layout", "POLISH", penalty=0),
        ]
        default = compute_score(findings)
        self.assertEqual(default["script_score"], 5)
        self.assertEqual(default["script_penalties"], {
            "copy": {"uncapped": 11, "cap": 10, "applied": 10},
            "layout": {"uncapped": 0, "cap": 15, "applied": 0},
            "new-category": {"uncapped": 19.5, "cap": 15, "applied": 15},
            "typography": {"uncapped": 99, "cap": 15, "applied": 15},
            "visual": {"uncapped": 24, "cap": 20, "applied": 20},
        })
        custom = compute_score(findings, category_caps={"copy": 0, "new-category": 4})
        self.assertEqual(custom["script_score"], 26)
        self.assertEqual(custom["script_penalties"], {
            **default["script_penalties"],
            "copy": {"uncapped": 11, "cap": 0, "applied": 0},
            "new-category": {"uncapped": 19.5, "cap": 4, "applied": 4},
        })

    def test_noncritical_judge_finding_does_not_deduct_script_points(self):
        score = compute_score(
            [_finding(), _finding("visual", layer="judge", penalty=40)],
            {"tone": 1, "structure": 2}, expected_judge_criteria=RUBRIC,
        )
        self.assertEqual(score["script_score"], 57)
        self.assertNotIn("visual", score["script_penalties"])
        self.assertEqual(score["judge_score"], 26.2)
        self.assertEqual(score["final_score"], 83)
        self.assertEqual(score["verdict"], "ACCEPTABLE")

    def test_missing_incomplete_and_explicit_zero_judge_are_distinct(self):
        rubric = ("tone", "structure", "evidence")
        cases = (
            (None, "MISSING", ["evidence", "structure", "tone"], "PENDING_JUDGE"),
            ({}, "MISSING", ["evidence", "structure", "tone"], "PENDING_JUDGE"),
            ({"structure": 2}, "INCOMPLETE", ["evidence", "tone"], "PENDING_JUDGE"),
            (dict.fromkeys(rubric, 0), "COMPLETE", [], "NEEDS_FIX"),
        )
        for judge, state, missing, verdict in cases:
            with self.subTest(judge=judge):
                score = compute_score([], judge, expected_judge_criteria=rubric)
                self.assertEqual(score["judge_status"], state)
                self.assertEqual(score["missing_judge_criteria"], missing)
                self.assertEqual(score["judge_score"], 0)
                self.assertEqual(score["final_score"], 65)
                self.assertEqual(score["verdict"], verdict)
                self.assertEqual(score["score_is_provisional"], state != "COMPLETE")

    def test_missing_judge_is_pending_even_below_blocked_threshold(self):
        score = compute_score([_finding()])
        self.assertEqual(score["judge_status"], "MISSING")
        self.assertEqual(score["final_score"], 57)
        self.assertEqual(score["verdict"], "PENDING_JUDGE")

    def test_explicit_valid_legacy_review_without_a_rubric(self):
        score = compute_score([], {"structure": 2})
        self.assertEqual(score["judge_status"], "COMPLETE")
        self.assertEqual(score["missing_judge_criteria"], [])
        self.assertEqual(score["final_score"], 100)
        self.assertEqual(score["verdict"], "READY")

    def test_verdict_boundaries_and_python_rounding(self):
        cases = (
            (41, 59, "BLOCKED"), (40, 60, "NEEDS_FIX"),
            (26, 74, "NEEDS_FIX"), (25, 75, "ACCEPTABLE"),
            (11, 89, "ACCEPTABLE"), (10, 90, "READY"),
            (10.5, 90, "READY"), (11.5, 88, "ACCEPTABLE"),
            (0, 100, "READY"),
        )
        for penalty, expected_score, expected_verdict in cases:
            with self.subTest(penalty=penalty):
                score = compute_score(
                    [_finding(penalty=penalty)], FULL_JUDGE, {"copy": 65},
                    expected_judge_criteria=RUBRIC,
                )
                self.assertEqual(score["final_score"], expected_score)
                self.assertEqual(score["verdict"], expected_verdict)
        floor = compute_score(
            [_finding(penalty=100)], dict.fromkeys(RUBRIC, 0), {"copy": 100},
            expected_judge_criteria=RUBRIC,
        )
        self.assertEqual(floor["script_score"], 0)
        self.assertEqual(floor["final_score"], 0)
        self.assertEqual(floor["verdict"], "BLOCKED")

    def test_invalid_penalties_and_caps(self):
        invalid = (-1, float("nan"), float("inf"), float("-inf"), "8", "invalid", True, None)
        for value in invalid:
            with self.subTest(field="penalty", value=value):
                with self.assertRaises(ValueError):
                    compute_score([_finding(penalty=value)])
            with self.subTest(field="cap", value=value):
                with self.assertRaises(ValueError):
                    compute_score([], category_caps={"copy": value})

    def test_invalid_judge_scores_and_rubric_keys(self):
        for value in (-1, 3, 1.25, 1.0, "2", None, True, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    compute_score([], {"tone": value}, expected_judge_criteria=RUBRIC)
        for judge in ({"other": 2}, {"tone": 2, "other": 1}, {"": 1}, {3: 1}):
            with self.subTest(judge=judge):
                with self.assertRaises(ValueError):
                    compute_score([], judge, expected_judge_criteria=RUBRIC)
        for rubric in ([], ["tone", "tone"], [""], [3], "tone"):
            with self.subTest(rubric=rubric):
                with self.assertRaises(ValueError):
                    compute_score([], expected_judge_criteria=rubric)

    def test_sha256_binds_exact_bytes_not_path(self):
        data = bytes(range(256)) * 257
        changed = data + b"\x00"
        with _temp_case() as tmp:
            first, second = Path(tmp) / "first.bin", Path(tmp) / "second.bin"
            first.write_bytes(data)
            second.write_bytes(data)
            digest = compute_score([], target_file=first)["target_sha256"]
            self.assertEqual(digest, hashlib.sha256(data).hexdigest())
            self.assertEqual(compute_score([], target_file=str(second))["target_sha256"], digest)
            first.write_bytes(changed)
            changed_digest = compute_score([], target_file=first)["target_sha256"]
            self.assertEqual(changed_digest, hashlib.sha256(changed).hexdigest())
            self.assertNotEqual(digest, changed_digest)
        self.assertNotIn("target_sha256", compute_score([]))

    def test_invalid_or_missing_target_does_not_silently_omit_hash(self):
        with _temp_case() as tmp:
            with self.assertRaises(FileNotFoundError):
                compute_score([], target_file=Path(tmp) / "missing.pptx")
            with self.assertRaises(OSError):
                compute_score([], target_file=Path(tmp))


class AuditScoreIntegrationTests(TestCase):
    def test_pptx_text_mutation_triggers_real_anti_fabrication_gate(self):
        from pptx import Presentation
        from pptx.util import Inches

        from check_anti_fabrication import run_audit

        with _temp_case() as tmp:
            folder = Path(tmp)
            source, evidence = folder / "source.md", folder / "evidence.txt"
            source.write_text("Expected renewal rate: 10%\n", encoding="utf-8")
            evidence.write_text("Verified renewal rate: 10%\n", encoding="utf-8")
            for label, percentage in (("clean", "10%"), ("mutated", "99%")):
                with self.subTest(variant=label):
                    pptx_path = folder / f"{label}.pptx"
                    deck = Presentation()
                    slide = deck.slides.add_slide(deck.slide_layouts[6])
                    slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1)).text = (
                        f"Renewal rate: {percentage}"
                    )
                    deck.save(str(pptx_path))

                    audit = run_audit(source_path=source, evidence_path=evidence, pptx_path=pptx_path, final=True)
                    score = audit["score"]
                    self.assertEqual(score["judge_status"], "MISSING")
                    self.assertEqual(score["judge_score"], 0)
                    self.assertEqual(score["target_sha256"], hashlib.sha256(pptx_path.read_bytes()).hexdigest())
                    if label == "clean":
                        self.assertEqual(audit["status"], "PASS")
                        self.assertEqual(audit["findings"], [])
                        self.assertEqual(score["verdict"], "PENDING_JUDGE")
                        self.assertEqual(score["final_score"], 65)
                    else:
                        self.assertEqual(audit["status"], "BLOCKED")
                        self.assertEqual(audit["hard_gate_count"], 1)
                        finding, = audit["findings"]
                        self.assertEqual(finding["rule_id"], "SLIDE-FACT-16")
                        self.assertEqual(finding["location"], "pptx slide 1")
                        self.assertIn(percentage, finding["message"])
                        self.assertTrue(score["hard_gate_failed"])
                        self.assertEqual(score["verdict"], "BLOCKED")
                        self.assertEqual(score["final_score"], 59)

    def test_clean_canva_audit_does_not_supply_a_fabricated_judge_score(self):
        from canva_bridge import verify_canva_design

        fixture = json.loads((ROOT / "evals" / "canva_bridge_cases.json").read_text(encoding="utf-8"))
        audit = verify_canva_design(fixture["sample_slide_spec"], fixture["mock_read_design_ok"])
        self.assertIn(audit["status"], {"PASS", "PASS_WITH_WARNINGS"})
        score = audit["slop_score"]
        self.assertEqual(score["judge_status"], "MISSING")
        self.assertEqual(score["judge_score"], 0)
        self.assertEqual(score["verdict"], "PENDING_JUDGE")
