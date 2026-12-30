"""Regression checks for router-bound style scoring and its measured rules."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from pptx import Presentation
from pptx.util import Inches, Pt

from core.route_request import route_request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'skills/slide-slop/scripts'))
from score_slide_review import score_routed_review


def route(style_id):
    return route_request({'output_type':'slide','mode':'FIX','language':'vi','style_id':style_id})


def spec(style_id, **fields):
    return {'style_id':style_id, 'slides':[{'title':'Working slide', **fields}]}


def spec_ledger(provenance='original'):
    return {'rounds':{'spec':{'judge_complete':True,'provenance':provenance}}, 'issues':[]}


def temp():
    root = ROOT/'.anti-slop'
    root.mkdir(exist_ok=True)
    return TemporaryDirectory(dir=root, prefix='style-route-')


def pptx(path):
    p=Presentation()
    for i in range(2):
        s=p.slides.add_slide(p.slide_layouts[6]); t=s.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(2))
        run=t.text_frame.paragraphs[0].add_run(); run.text=' '.join(['Visible']*27); run.font.size=Pt(18)
    p.save(path)


class RoutedStyleTests(TestCase):
    def test_rejects_unresolved_plan_and_noncanonical_style_file(self):
        with self.assertRaisesRegex(ValueError, 'ROUTED'):
            score_routed_review(spec_ledger(), {'status':'DISAMBIGUATE'})
        plan=route('western-keynote'); plan['style_file']=route('jp-corporate')['style_file']
        with self.assertRaisesRegex(ValueError, 'does not match the registry'):
            score_routed_review(spec_ledger(), plan)

    def test_mismatch_requires_benchmark(self):
        source=spec('jp-corporate', bullets=[' '.join(['body']*27)])
        plan=route('western-keynote')
        with self.assertRaisesRegex(ValueError, 'differs'):
            score_routed_review(spec_ledger(),plan,spec=source)
        result=score_routed_review(spec_ledger(),plan,spec=source,benchmark=True,keynote_variant='strict')
        self.assertTrue(result['style_route']['benchmark'])
        self.assertIsNone(result['delivery_score'])
        self.assertIn('density',{f['check_id'] for f in result['issues']})

    def test_japanese_density_from_body_not_header(self):
        deck=spec('jp-corporate', bullets=['文'*301]); deck['slides'][0]['title']='文'*800
        r=score_routed_review(spec_ledger(), route('jp-corporate'), spec=deck)
        row=next(c for c in r['style_checks']['spec']['checks'] if c['check_id']=='density')
        self.assertEqual(row['evidence'],[{'slide':1,'value':301,'limit':300}])
        self.assertEqual(r['style_route']['style_id'],'jp-corporate')

    def test_keynote_variants_do_not_share_strict_limits(self):
        plan=route('western-keynote'); deck=spec('western-keynote', layout='corp_cover', bullets=[' '.join(['word']*35)])
        with self.assertRaisesRegex(ValueError, 'variant conflicts'):
            score_routed_review(spec_ledger(),plan,spec=deck,keynote_variant='strict')
        r=score_routed_review(spec_ledger(),plan,spec=deck)
        self.assertEqual(r['style_route']['keynote_variant'],'corporate')
        self.assertNotIn('density',{x['check_id'] for x in r['issues']})
        with self.assertRaisesRegex(ValueError, 'needs --keynote-variant'):
            score_routed_review(spec_ledger('extracted'),plan)

    def test_same_pptx_uses_two_different_pack_limits_and_notes_are_separate(self):
        with temp() as d:
            p=Path(d)/'fixture.pptx'; pptx(p)
            data={'rounds':{'render':{'judge_complete':True}},'issues':[]}
            standard=score_routed_review(data,route('standard-clean'),render_file=p)
            keynote=score_routed_review(data,route('western-keynote'),render_file=p,keynote_variant='strict')
            benchmark=score_routed_review(data,route('western-keynote'),render_file=p,keynote_variant='strict',benchmark=True)
            self.assertEqual(keynote['rounds']['render']['target_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(standard['delivery_score'],100)
        self.assertEqual(keynote['rounds']['render']['routed_score']['design_script_score'],35)
        self.assertEqual(keynote['rounds']['render']['script_score'],20)
        self.assertEqual(keynote['delivery_score'],56)
        self.assertIsNone(benchmark['delivery_score'])
        self.assertIsNone(benchmark['delivery_slop_score'])
        self.assertEqual(benchmark['benchmark_score'],56)

    def test_duplicate_auto_issue_cannot_penalize_twice(self):
        with temp() as d:
            p=Path(d)/'fixture.pptx'; pptx(p)
            data=spec_ledger('extracted'); data['issues']=[{'id':'J1','rule_id':'SLIDE-FONT-04','layer':'script','rounds':['spec']}]
            with self.assertRaisesRegex(ValueError,'overlaps auto:font_floor'):
                score_routed_review(data,route('western-keynote'),structure_pptx=p,keynote_variant='strict')

    def test_no_structure_and_no_manual_rubric_is_pending(self):
        result=score_routed_review(spec_ledger('extracted'),route('jp-corporate'))
        self.assertEqual(result['style_checks']['spec']['status'],'NOT_CHECKED')
        self.assertIsNone(result['rounds']['spec']['routed_score']['score'])
