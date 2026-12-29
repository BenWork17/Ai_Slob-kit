"""Local round-trip smoke tests; generated input/output stays under .anti-slop."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf as pdf

from pdf_to_html import choose_content, stylesheet

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(__file__).with_name('pdf_to_html.py')
TITLE = 'Status & limits'
BODY = 'Actual: 0; delta: -2 kg.'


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
        for style, background, size in (('western-keynote', '#0B0D10', '44pt'), ('academic-defense', '#FFFFFF', '24pt'),
                                        ('jp-corporate', '#FFFFFF', '20pt'), ('standard-clean', '#FFFFFF', '22pt')):
            with self.subTest(style=style):
                result, info, out = self.invoke(style, '--style', style)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(info['routing']['resolved_style_id'], style)
                self.assertEqual([p['mode'] for p in info['pages']], ['structured_html', 'source_page', 'source_page'])
                self.assertIn('SOURCE_VISUAL', info['pages'][1]['reasons'])
                self.assertIn('SCAN_OR_NO_EXTRACTABLE_TEXT', info['pages'][2]['warnings'])
                markup = out.read_text(encoding='utf-8')
                self.assertIn(f'--slide-bg:{background}', markup)
                self.assertIn(f'--title-size:{size}', markup)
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

    def test_preserve_all_pages(self):
        result, info, out = self.invoke('preserve', '--style', 'jp-corporate', '--preserve-pages')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(info['source_pages'], 3)
        self.assertTrue(all('PRESERVE_PAGES_REQUESTED' in page['reasons'] for page in info['pages']))
        self.assertEqual(out.read_text(encoding='utf-8').count('src="data:image/png;base64,'), 3)


if __name__ == '__main__':
    unittest.main()
