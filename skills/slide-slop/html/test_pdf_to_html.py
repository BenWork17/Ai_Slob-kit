"""Local round-trip smoke tests; generated input/output stays under .anti-slop."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf as pdf
import yaml

from html_adapter import render_html
from pdf_to_html import choose_content, render_native, stylesheet
from slide_style import canvas_variables

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(__file__).with_name('pdf_to_html.py')
TITLE = 'Status & limits'
BODY = 'Actual: 0; delta: -2 kg.'


def style_pack(name):
    path = ROOT / 'skills' / 'slide-slop' / 'styles' / f'{name}.yaml'
    return yaml.safe_load(path.read_text(encoding='utf-8'))


class Conversion(unittest.TestCase):
    def setUp(self):
        work = ROOT / '.anti-slop'
        work.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='pdf-html-test-', dir=work)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.pdf = self.path / 'sample.pdf'
        with pdf.open() as doc:
            page = doc.new_page(width=960, height=540)
            page.insert_text((65, 85), TITLE, fontsize=42)
            page.insert_text((65, 157), BODY, fontsize=21)
            page = doc.new_page(width=960, height=540)
            page.insert_text((65, 85), 'Visual evidence', fontsize=42)
            page.draw_rect(pdf.Rect(65, 156, 430, 170), color=(0, .4, .6), fill=(0, .4, .6))
            page.insert_text((65, 220), 'Baseline: 0 cases', fontsize=21)
            page = doc.new_page(width=960, height=540)
            page.draw_rect(pdf.Rect(70, 100, 455, 375), fill=(.6, .2, .4))
            doc.save(self.pdf)

    def invoke(self, name, *options):
        out = self.path / f'{name}.html'
        report = self.path / f'{name}.json'
        result = subprocess.run([sys.executable, str(SCRIPT), '--pdf', str(self.pdf),
                                 '--out-html', str(out), '--out-report', str(report), *options],
                                cwd=ROOT, text=True, capture_output=True)
        info = json.loads(report.read_text(encoding='utf-8')) if report.exists() else None
        return result, info, out

    def write_spec(self, number=3, body=BODY):
        path = self.path / 'spec.json'
        slides = [dict(title=TITLE, bullets=[body], speaker_notes='Provided by the slide author.'),
                  dict(title='Visual evidence', bullets=['Baseline: 0 cases']), dict(title='Unknown scan')]
        path.write_text(json.dumps(dict(style_id='western-keynote', slides=slides[:number])), encoding='utf-8')
        return str(path)

    def test_same_pdf_different_style_same_data(self):
        for style in ('western-keynote', 'academic-defense', 'jp-corporate', 'standard-clean'):
            with self.subTest(style=style):
                pack = style_pack(style)
                result, info, out = self.invoke(style, '--style', style)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(info['routing']['resolved_style_id'], style)
                self.assertEqual([p['mode'] for p in info['pages']], ['structured_html', 'source_page', 'source_page'])
                self.assertIn('SOURCE_VISUAL', info['pages'][1]['reasons'])
                self.assertIn('SCAN_OR_NO_EXTRACTABLE_TEXT', info['pages'][2]['warnings'])
                markup = out.read_text(encoding='utf-8')
                self.assertIn(f'--slide-bg:{pack["palette"]["background"]};', markup)
                self.assertIn(f'--slide-title-pt:{pack["layout_defaults"]["title_pt"]};', markup)
                self.assertIn(f'--slide-body-pt:{pack["layout_defaults"]["body_pt"]};', markup)
                self.assertIn('style="--slide-aspect:1.77777778;', markup)
                self.assertEqual(info['pages'][0]['source_size_pt'], [960.0, 540.0])
                self.assertIn('Status &amp; limits', markup)
                self.assertIn(BODY, markup)
                self.assertEqual(markup.count('src="data:image/png;base64,'), 2)
                self.assertNotIn('<script src=', markup)

    def test_sidecar_precedence_and_exact_match(self):
        path = self.write_spec()
        result, info, out = self.invoke('with-spec', '--spec', path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['routing']['resolved_style_id'], 'western-keynote')
        markup = out.read_text(encoding='utf-8')
        self.assertIn(f'<li>{BODY}</li>', markup)
        self.assertIn('Provided by the slide author.', markup)
        result, info, _ = self.invoke('override', '--spec', path, '--style', 'jp-corporate')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('STYLE_OVERRIDE_EXPLICIT', info['warnings'])
        result, info, out = self.invoke('conflict', '--spec', self.write_spec(body='Actual: 0; delta: -99 kg.'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('SPEC_TEXT_NOT_EXACT_PAGE_MATCH', info['pages'][0]['reasons'])
        self.assertNotIn('-99 kg', out.read_text(encoding='utf-8'))
        self.assertNotIn('Provided by the slide author.', out.read_text(encoding='utf-8'))
        result, _, out = self.invoke('bad-count', '--spec', self.write_spec(number=2))
        self.assertEqual(result.returncode, 1)
        self.assertFalse(out.exists())

    def test_optional_nulls_in_sidecar(self):
        path = Path(self.write_spec())
        spec = json.loads(path.read_text(encoding='utf-8'))
        spec['meta'] = {'date_stamp': None}
        spec['slides'][0].update(section=None, subtitle=BODY, bullets=None, callout=None,
                                 source_citation=None, layout=None, speaker_notes=None)
        path.write_text(json.dumps(spec), encoding='utf-8')
        result, info, out = self.invoke('with-null-optionals', '--spec', str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['pages'][0]['mode'], 'structured_html')
        self.assertIn(BODY, out.read_text(encoding='utf-8'))

        # A null required field is still invalid, not silently converted to text.
        spec['slides'][0]['title'] = None
        path.write_text(json.dumps(spec), encoding='utf-8')
        result, _, out = self.invoke('with-null-title', '--spec', str(path))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(out.exists())

    def test_converter_helpers_allow_optional_nulls(self):
        content, reasons = choose_content([TITLE, BODY], TITLE, {
            'title': TITLE, 'subtitle': BODY, 'section': None, 'layout': None,
            'bullets': None, 'callout': None, 'source_citation': None,
        }, {})
        self.assertEqual(reasons, [])
        self.assertEqual(content['title'], TITLE)
        default = stylesheet({})
        self.assertEqual(stylesheet({'layout_defaults': None}), default)
        self.assertEqual(stylesheet({'font_family': None, 'min_font_pt': None, 'layout_defaults': {
            'title_pt': None, 'body_pt': None, 'margins': {'x_in': None, 'top_in': None},
        }}), default)

    def test_ambiguous_and_hinted_routing(self):
        result, info, out = self.invoke('ambiguous')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(info['status'], 'DISAMBIGUATE')
        self.assertFalse(out.exists())
        result, info, _ = self.invoke('hinted', '--hint', 'academic seminar')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['routing']['resolved_style_id'], 'academic-defense')

    def test_mixed_pdf_page_ratios(self):
        self.pdf = self.path / 'mixed.pdf'
        with pdf.open() as doc:
            for width in (720, 960):
                page = doc.new_page(width=width, height=540)
                page.insert_text((65, 85), TITLE, fontsize=42)
                page.insert_text((65, 157), BODY, fontsize=21)
            doc.save(self.pdf)
        result, info, output = self.invoke('mixed', '--style', 'western-keynote')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['structured_pages'], 2)
        markup = output.read_text(encoding='utf-8')
        self.assertIn('style="--slide-aspect:1.33333333;', markup)
        self.assertIn('style="--slide-aspect:1.77777778;', markup)
        self.assertEqual(markup.count(BODY), 2)

    def test_preserve_all_pages(self):
        result, info, out = self.invoke('preserve', '--style', 'jp-corporate', '--preserve-pages')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['source_pages'], 3)
        self.assertTrue(all('PRESERVE_PAGES_REQUESTED' in page['reasons'] for page in info['pages']))
        self.assertEqual(out.read_text(encoding='utf-8').count('src="data:image/png;base64,'), 3)


class HtmlStyleParity(unittest.TestCase):
    def test_spec_html_and_pdf_share_style_dimensions(self):
        for name in ('jp-corporate', 'academic-defense', 'western-keynote', 'standard-clean'):
            with self.subTest(style=name):
                pack = style_pack(name)
                slide = dict(layout='cover', title=TITLE, section='Source section', source_citation='Source citation')
                markup = render_html({'style_id': name, 'aspect_ratio': '4:3', 'slides': [slide]})
                self.assertIn(stylesheet(pack)['variables'], markup)
                self.assertIn('"' + pack['font_family'] + '"', markup)
                self.assertIn('--slide-aspect:1.33333333;', markup)
                pdf_markup = render_native(slide, pack, 1, canvas_variables(10))
                self.assertIn('Source citation', markup)
                self.assertIn('Source citation', pdf_markup)
                if name in ('jp-corporate', 'western-keynote'):
                    self.assertIn('class="source-context"', markup)
                    self.assertIn('class="source-context"', pdf_markup)
                    self.assertNotIn('class="slide-footer"', markup)
                    self.assertNotIn('class="attribution"', pdf_markup)
                if name == 'jp-corporate':
                    self.assertNotIn('class="slide-accent-bar"', markup)
                    self.assertIn('no-left-strip no-top-strip', markup)
                    self.assertIn('"Meiryo"', markup)
                self.assertEqual('class="slide-wrap theme-dark' in markup, name == 'western-keynote')

    def test_academic_formula_is_embedded_next_to_intuition(self):
        formula = r'\frac{1}{2}'
        markup = render_html({'style_id': 'academic-defense', 'slides': [
            {'title': 'Formula', 'math_latex': formula, 'bullets': ['Source explanation']},
        ]})
        self.assertIn('class="math-intuition"', markup)
        self.assertIn('src="data:image/png;base64,', markup)
        self.assertIn('Source explanation', markup)
        self.assertNotIn(formula, markup)


if __name__ == '__main__':
    unittest.main()
