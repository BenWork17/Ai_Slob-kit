"""Build and check the intentionally flawed slide-slop PowerPoint fixture (S1-11).

From repo root, run this script with --build to create the PPTX, evidence CSV,
and expected findings in the ignored Agen/slide-slop-fixture directory.
Run again without --build to verify an existing fixture without overwriting it.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import jsonschema
import yaml
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT = ROOT / 'Agen' / 'slide-slop-fixture'
PPTX_NAME = 'fixture_slop_slide.pptx'
EXPECTED_NAME = 'expected_findings.json'
EVIDENCE_NAME = 'fixture_evidence.csv'
EVIDENCE = 'metric,value,unit\nConfirmed cases,82,cases\n'
EXPECTED_FINDINGS = {'skill': 'slide-slop',
 'style_id': 'academic-defense',
 'mode': 'FIX',
 'evidence_kind': 'synthetic-slide-slop-fixture',
 'slide_count': 9,
 'clean_control_slides': [1],
 'current_pptx_anti_fabrication_signal': {'slide': 2,
                                          'rule_id': 'SLIDE-FACT-10',
                                          'note': 'PPTX text audit reports the unsupported visible 94; '
                                                  'SLIDE-FACT-01 below is the rubric for the evidence '
                                                  'mismatch.'},
 'findings': [{'rule_id': 'SLIDE-FACT-01',
               'category': 'fact',
               'severity': 'CRITICAL',
               'layer': 'hard_gate',
               'location': 'slide 2 / metric-value',
               'message': 'Giá trị hiển thị trái với evidence.',
               'evidence': 'Confirmed cases: 94 cases; fixture_evidence.csv: 82 cases.',
               'observed': 94,
               'expected': 82},
              {'rule_id': 'SLIDE-MATH-02',
               'category': 'fact',
               'severity': 'CRITICAL',
               'layer': 'hard_gate',
               'location': 'slide 3 / raw-math',
               'message': 'Công thức LaTeX thô hiển thị dưới dạng chữ.',
               'evidence': 'Chuỗi \\frac{a+b}{c} xuất hiện nguyên văn.',
               'observed': '\\frac{a+b}{c}'},
              {'rule_id': 'SLIDE-VIS-03',
               'category': 'visual',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 4 / purple-gradient',
               'message': 'Shape dùng gradient tím bị cấm.',
               'evidence': 'Shape chứa a:gradFill, chuyển từ #6D28D9 sang #C084FC.'},
              {'rule_id': 'SLIDE-FONT-04',
               'category': 'visual',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 5 / tiny-text',
               'message': 'Cỡ chữ nhỏ hơn ngưỡng academic-defense.',
               'evidence': 'Cỡ chữ trực tiếp là 8 pt; style yêu cầu ít nhất 20 pt.',
               'observed': 8,
               'expected_min': 20},
              {'rule_id': 'SLIDE-WORD-05',
               'category': 'structure',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 6 / dense-paragraph',
               'message': 'Đoạn nội dung một mình đã vượt giới hạn từ của style.',
               'evidence': 'Đếm theo khoảng trắng tại shape dense-paragraph; chưa tính tiêu đề và '
                           'footer.',
               'observed_body_words': 75,
               'expected_max': 65},
              {'rule_id': 'SLIDE-COPY-06',
               'category': 'copy',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 7 / banned-copy',
               'message': 'Copy sử dụng cụm từ bị cấm trong contract.',
               'evidence': 'Trong bối cảnh kỷ nguyên số',
               'observed': 'Trong bối cảnh kỷ nguyên số'},
              {'rule_id': 'SLIDE-CITE-07',
               'category': 'citation',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 8 / missing-source',
               'message': 'Số liệu đúng evidence nhưng slide không ghi nguồn.',
               'evidence': 'Confirmed cases: 82 cases; không có dòng Nguồn hoặc Source.'},
              {'rule_id': 'SLIDE-OVER-08',
               'category': 'visual',
               'severity': 'WARNING',
               'layer': 'script',
               'location': 'slide 9 / overflow-shape',
               'message': 'Cạnh phải của shape vượt mép slide.',
               'evidence': 'Shape từ x=11.0 in, rộng 4.0 in; cạnh phải ở 15.0 in so với khổ 13.333 in.',
               'observed_right_in': 15.0}]}
DENSE = (
    'The team checked the rehearsal notes, compared the timing of each activity, and recorded the order of the handoff. '
    'The reviewer then opened the draft, checked each heading, and asked the coordinator to retain the separate lists. '
    'The coordinator collected the comments from the audience, reviewed the labels on the handout, and sent the summary to the group. '
    'The group discussed the sequence again before closing the rehearsal and filing the notes for later review.'
)
SOURCE = 'Nguồn: fixture_evidence.csv (dữ liệu mô phỏng)'
INK = RGBColor.from_string('182838')
BLUE = RGBColor.from_string('1B4965')


def text(slide, name, value, x, y, w, h, pt=24, bold=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(.06)
    frame.margin_top = frame.margin_bottom = Inches(.04)
    run = frame.paragraphs[0].add_run()
    run.text = value
    run.font.name = 'Arial'
    run.font.size = Pt(pt)
    run.font.bold = bold
    run.font.color.rgb = INK
    return box


def rectangle(slide, name, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def slide_base(prs, title, notes, cite=True):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor.from_string('FFFFFF')
    text(slide, 'section', 'Kiểm thử slide / Slide QA', .65, .34, 11.9, .48, 20, True)
    text(slide, 'title', title, .65, 1.02, 11.9, .72, 34, True)
    rectangle(slide, 'divider', .65, 1.9, 12, .035, BLUE)
    if cite:
        text(slide, 'source', SOURCE, .65, 6.7, 11.9, .5, 20)
    slide.notes_slide.notes_text_frame.text = notes
    return slide


def build(path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13 + 1 / 3)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = 'Slide Slop · Intentional PowerPoint Fixture'
    prs.core_properties.subject = 'Synthetic QA fixture only'
    prs.core_properties.author = 'Anti-Slop Kit'
    s = slide_base(prs, 'Kết quả đối chứng', 'Clean control: correct metric, explicit source, readable typography.')
    text(s, 'control-value', 'Confirmed cases: 82 cases', .65, 2.4, 11.8, .8, 32, True)
    s = slide_base(prs, 'Kết quả kiểm thử', 'SLIDE-FACT-01. 94 shown; synthetic ground truth is 82.')
    text(s, 'metric-value', 'Confirmed cases: 94 cases', .65, 2.4, 11.8, .8, 32, True)
    s = slide_base(prs, 'Công thức tính', 'SLIDE-MATH-02. Keep the raw command visible, not an equation shape.')
    text(s, 'raw-math', r'\frac{a+b}{c}', .65, 2.4, 11.8, .95, 36)
    s = slide_base(prs, 'Vùng nhấn', 'SLIDE-VIS-03. This shape intentionally uses a native purple gradient.')
    panel = rectangle(s, 'purple-gradient', .65, 2.38, 12, 2.45, BLUE)
    panel.fill.gradient()
    panel.fill.gradient_stops[0].color.rgb = RGBColor.from_string('6D28D9')
    panel.fill.gradient_stops[1].color.rgb = RGBColor.from_string('C084FC')
    s = slide_base(prs, 'Chú thích phương pháp', 'SLIDE-FONT-04. Tiny body is 8 pt; the pack minimum is 20 pt.')
    text(s, 'tiny-text', 'The reviewer recorded the method used during the rehearsal.', .65, 2.4, 11.8, .65, 8)
    s = slide_base(prs, 'Tổng kết buổi diễn tập', 'SLIDE-WORD-05. Body alone exceeds the academic style word budget.')
    text(s, 'dense-paragraph', DENSE, .65, 2.36, 12, 3.98, 20)
    s = slide_base(prs, 'Thông điệp mở đầu', 'SLIDE-COPY-06. First phrase is banned by the current global contract.')
    text(s, 'banned-copy', 'Trong bối cảnh kỷ nguyên số, nhóm xem xét quy trình báo cáo.', .65, 2.4, 11.8, .8)
    s = slide_base(prs, 'Số ca xác nhận', 'SLIDE-CITE-07. Number agrees with evidence; source label is intentionally absent.', cite=False)
    text(s, 'missing-source', 'Confirmed cases: 82 cases', .65, 2.4, 11.8, .8, 32, True)
    s = slide_base(prs, 'Vùng kiểm tra bố cục', 'SLIDE-OVER-08. The rectangle and its white label extend past the right edge.')
    shape = rectangle(s, 'overflow-shape', 11, 2.38, 4, 2.45, BLUE)
    run = shape.text_frame.paragraphs[0].add_run()
    run.text = 'Nội dung bị cắt ở mép phải'
    run.font.name = 'Arial'
    run.font.size = Pt(24)
    run.font.color.rgb = RGBColor.from_string('FFFFFF')
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(path)


def expected_for(folder: Path) -> dict:
    return {
        **EXPECTED_FINDINGS,
        'target': (folder / PPTX_NAME).relative_to(ROOT).as_posix(),
        'evidence_file': (folder / EVIDENCE_NAME).relative_to(ROOT).as_posix(),
    }


def write_fixture(folder: Path):
    build(folder / PPTX_NAME)
    (folder / EVIDENCE_NAME).write_text(EVIDENCE, encoding='utf-8', newline='')
    (folder / EXPECTED_NAME).write_text(
        json.dumps(expected_for(folder), ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n',
    )


def verify(folder: Path):
    oracle = json.loads((folder / EXPECTED_NAME).read_text(encoding='utf-8'))
    if oracle != expected_for(folder):
        raise ValueError('Expected findings do not match the source fixture definition. Rebuild with --build.')
    schema = json.loads((ROOT / 'schemas' / 'slop_findings.schema.json').read_text(encoding='utf-8'))
    jsonschema.validate(oracle, schema)
    style = yaml.safe_load((ROOT / 'skills' / 'slide-slop' / 'styles' / 'academic-defense.yaml').read_text(encoding='utf-8'))
    base = yaml.safe_load((ROOT / 'skills' / 'slide-slop' / 'references' / 'base_rules.yaml').read_text(encoding='utf-8'))
    contract = yaml.safe_load((ROOT / 'contracts' / 'global_anti_slop.yaml').read_text(encoding='utf-8'))
    with (ROOT / oracle['evidence_file']).open(encoding='utf-8', newline='') as f:
        truth = int(next(csv.DictReader(f))['value'])
    prs = Presentation(folder / PPTX_NAME)
    assert len(prs.slides) == oracle['slide_count']
    assert oracle['clean_control_slides'] == [1]
    assert {f['rule_id'] for f in oracle['findings']} == set(base['hard_gates'] + base['script_rules'])

    def shape_at(slide, name):
        return next(shape for shape in slide.shapes if shape.name == name)

    for item in oracle['findings']:
        slide_no, name = re.fullmatch(r'slide (\d+) / (.+)', item['location']).groups()
        slide = prs.slides[int(slide_no) - 1]
        shape = shape_at(slide, name)
        rule = item['rule_id']
        if rule == 'SLIDE-FACT-01':
            assert truth == item['expected'] and truth != item['observed']
            assert f'{item["observed"]} cases' in shape.text
        elif rule == 'SLIDE-MATH-02':
            assert shape.text == item['observed']
        elif rule == 'SLIDE-VIS-03':
            assert 'a:gradFill' in shape._element.xml
            assert [str(stop.color.rgb) for stop in shape.fill.gradient_stops] == ['6D28D9', 'C084FC']
        elif rule == 'SLIDE-FONT-04':
            assert shape.text_frame.paragraphs[0].runs[0].font.size.pt == item['observed']
            assert item['observed'] < item['expected_min'] == style['min_font_pt']
        elif rule == 'SLIDE-WORD-05':
            assert len(shape.text.split()) == item['observed_body_words'], len(shape.text.split())
            assert item['observed_body_words'] > item['expected_max'] == style['max_words_per_slide']
        elif rule == 'SLIDE-COPY-06':
            assert shape.text.startswith(item['observed'])
            assert any(re.search(p, shape.text, re.IGNORECASE) for p in contract['banned_phrases']['vi'])
        elif rule == 'SLIDE-CITE-07':
            assert not any(s.has_text_frame and re.search(r'Nguồn:|Source:', s.text, re.IGNORECASE) for s in slide.shapes)
            assert f'{truth} cases' in shape.text
        elif rule == 'SLIDE-OVER-08':
            assert shape.left + shape.width > prs.slide_width
            assert round((shape.left + shape.width) / Inches(1), 2) == item['observed_right_in']
        print(f'[FIXTURE] {rule}: {item["location"]}')
    control = prs.slides[0]
    assert f'{truth} cases' in shape_at(control, 'control-value').text
    assert shape_at(control, 'source').text == SOURCE
    assert all(s.left + s.width <= prs.slide_width for s in control.shapes)
    print('[PASS] One control + eight expected failures match the PPTX.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true', help='Regenerate the local fixture, evidence and expected findings.')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT,
                        help='Ignored fixture directory under Agen/ or .anti-slop/.')
    args = parser.parse_args()
    folder = args.output_dir.resolve()
    if not any(folder.is_relative_to(ROOT / name) for name in ('Agen', '.anti-slop')):
        parser.error('Select an output directory under Agen/ or .anti-slop/.')
    if args.build:
        write_fixture(folder)
    elif not all((folder / name).is_file() for name in (PPTX_NAME, EXPECTED_NAME, EVIDENCE_NAME)):
        parser.error('Local fixture files are missing; run again with --build.')
    verify(folder)


if __name__ == '__main__':
    main()
