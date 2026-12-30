"""Test the user-first slide review policy without external applications."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "slide-slop" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from score_slide_review import DESIGN_RULES, TEMPLATE_WEIGHTS, compute_template_score, score_review


def issue(id="J01", layer="judge", penalty=1, rounds=None, **extra):
    return dict(id=id, layer=layer, penalty=penalty, rounds=rounds or ["spec"], scope="presentation",
                location="Slide 5", evidence="So What", impact="Template label", fix="Name the takeaway", **extra)


def review(issues=None, judge_complete=True):
    return {"rounds": {"spec": {"judge_complete": judge_complete, "provenance": "extracted"}}, "issues": issues or []}


def template(levels):
    return {key: {"level": level, "evidence": f"Checked at slide {index}",
                  "cause_ids": [f"T{index}"] if level < 4 else []}
            for index, (key, level) in enumerate(zip(TEMPLATE_WEIGHTS, levels), 1)}


class SlideReviewTests(TestCase):
    def test_prompt_and_source_notes_do_not_auto_penalize(self):
        data = review()
        data["source_notes"] = ["Budget decision pending"]
        data["prompt_review"] = {"status": "UNMET", "evidence": "No logo despite user brief"}
        result = score_review(data)
        self.assertEqual(result["rounds"]["spec"]["slop_score"], 100)
        self.assertIsNone(result["delivery_slop_score"])
        self.assertEqual(result["prompt_review"]["status"], "UNMET")
        self.assertEqual(result["rounds"]["spec"]["provenance"], "extracted")

    def test_unfinished_judge_has_no_score(self):
        result = score_review(review(judge_complete=False))
        self.assertEqual(result["rounds"]["spec"]["verdict"], "PENDING_JUDGE")
        self.assertIsNone(result["rounds"]["spec"]["slop_score"])
        self.assertEqual(result["prompt_review"]["status"], "N/A")

    def test_repeat_cause_across_layers_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Repeated finding ID"):
            score_review(review([issue(), issue(layer="script", category="visual")]))

    def test_business_and_hard_gate_are_not_consumed(self):
        business = issue(); business["scope"] = "business"
        with self.assertRaisesRegex(ValueError, "only presentation"):
            score_review(review([business]))
        with self.assertRaisesRegex(ValueError, "not hard gates"):
            score_review(review([issue(severity="CRITICAL")]))

    def test_render_is_required_for_delivery_and_hash(self):
        data = review([issue("TONE", penalty=6, rounds=["spec", "render"]),
                       issue("DENSITY", layer="script", penalty=2, rounds=["spec", "render"], category="density"),
                       issue("CONTRAST", layer="script", penalty=3, rounds=["render"], category="visual")])
        data["rounds"]["render"] = {"judge_complete": True}
        data["template_review"] = template([3, 3, 3, 4, 4])
        with self.assertRaisesRegex(ValueError, "provided together"):
            score_review(data)
        scratch = ROOT / ".anti-slop"
        scratch.mkdir(exist_ok=True)
        with TemporaryDirectory(prefix="review-evals-", dir=scratch) as d:
            t = Path(d) / "output.html"
            t.write_bytes(b"<p>render fixture</p>")
            result = score_review(data, render_file=t)
        self.assertEqual(result["rounds"]["spec"]["slop_score"], 92)
        self.assertEqual(result["delivery_slop_score"], 89)
        self.assertEqual(result["rounds"]["render"]["target_sha256"], hashlib.sha256(b"<p>render fixture</p>").hexdigest())
        self.assertEqual(result["template"]["score"], 83)

    def test_script_penalties_and_custom_caps(self):
        data = review([issue("D", layer="script", penalty=3, category="visual")])
        data["category_caps"] = {"visual": 1.49}
        score = score_review(data)["rounds"]["spec"]
        self.assertEqual(score["script_penalties"]["visual"]["applied"], 1.49)
        self.assertEqual(score["slop_score"], 99)
        self.assertEqual(score["script_score"], 63.5)

    def test_template_weights_and_half_up_rounding(self):
        for levels, expected_raw, expected in (([3,4,4,4,4],93.75,94), ([3,3,3,4,4],82.5,83)):
            result = compute_template_score(template(levels))
            self.assertEqual(result["score_exact"], expected_raw)
            self.assertEqual(result["score"], expected)

    def test_template_missing_or_invalid_evidence(self):
        self.assertIsNone(compute_template_score({})["score"])
        with self.assertRaisesRegex(ValueError, "evidence"):
            compute_template_score({"readability": {"level": 4}})
        with self.assertRaisesRegex(ValueError, "integer"):
            compute_template_score({"readability": {"level": True, "evidence": "Measured"}})

    def test_template_rule_prevents_duplicate_cause(self):
        data = template([3,3,4,4,4])
        data["hierarchy"]["cause_ids"] = data["readability"]["cause_ids"]
        with self.assertRaisesRegex(ValueError, "repeats"):
            compute_template_score(data)


class LayoutFirstTests(TestCase):
    def ledger(self, levels=(4, 4, 2, 2, 3), findings=None):
        data = review(findings if findings is not None else [issue(penalty=7)])
        rubric = template(levels)
        for kind, entry in rubric.items():
            entry['rule_ids'] = list(DESIGN_RULES[kind])
        data['rounds']['spec']['design_review'] = rubric
        return data

    def test_no_source_limits_content_to_five_points(self):
        data = self.ledger((4, 4, 4, 4, 4), [issue(penalty=35)])
        result = score_review(data)
        layout = result['rounds']['spec']['layout_first']
        self.assertEqual((layout['score'], layout['design_weight'], layout['content_weight']), (95, 95, 5))
        self.assertEqual(layout['status'], 'PROVISIONAL_SPEC')
        self.assertIsNone(result['delivery_score'])

    def test_source_weight_only_after_comparison_and_existing_file(self):
        data = self.ledger((4, 4, 4, 4, 4), [issue(penalty=35)])
        with self.assertRaisesRegex(ValueError, 'both source_file'):
            score_review(data, source_file='missing.md')
        data['content_source_review'] = 'Compared slide 3 with paragraph 2.'
        with self.assertRaisesRegex(ValueError, 'both source_file'):
            score_review(data)
        scratch = ROOT / '.anti-slop'
        scratch.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=scratch) as d:
            p = Path(d)/'source.md'
            p.write_bytes(b'original content')
            result = score_review(data, source_file=p)
        layout = result['rounds']['spec']['layout_first']
        self.assertEqual((layout['score'], layout['design_weight'], layout['content_weight']), (75, 75, 25))
        self.assertEqual(result['content_source']['sha256'], hashlib.sha256(b'original content').hexdigest())

    def test_rule_mapping_and_partial_design(self):
        data = self.ledger()
        design = data['rounds']['spec']['design_review']
        del design['readability']
        self.assertIsNone(score_review(data)['rounds']['spec']['layout_first']['score'])
        design['hierarchy']['rule_ids'] = ['SLIDE-FACT-01']
        with self.assertRaisesRegex(ValueError, 'applicable shared design rules'):
            score_review(data)

    def test_design_finding_cannot_also_deduct_content(self):
        data = self.ledger()
        data['rounds']['spec']['design_review']['layout_fit']['cause_ids'] = ['J01']
        with self.assertRaisesRegex(ValueError, 'cannot also be a content deduction'):
            score_review(data)

    def test_render_supplies_delivery_and_template_without_double_script_deduction(self):
        data = self.ledger(findings=[issue('OVER', layer='script', penalty=5, category='layout', rounds=['spec','render']),
                                    issue(penalty=7, rounds=['spec','render'])])
        stage = data['rounds']['spec']
        data['rounds']['render'] = {'judge_complete':True, 'design_review':stage['design_review']}
        scratch = ROOT / '.anti-slop'
        scratch.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=scratch) as d:
            p = Path(d)/'render.html'
            p.write_text('<p>Slide</p>', encoding='utf-8')
            result = score_review(data, render_file=p)
            data['content_source_review'] = 'Invalid self-comparison'
            with self.assertRaisesRegex(ValueError, 'own upstream'):
                score_review(data, render_file=p, source_file=p)
        self.assertEqual(result['rounds']['render']['layout_first']['status'], 'COMPLETE')
        self.assertEqual(result['template']['score_exact'], 77.5)
        self.assertEqual(result['delivery_score'], 78)
        self.assertEqual(result['delivery_slop_score'], 88)
