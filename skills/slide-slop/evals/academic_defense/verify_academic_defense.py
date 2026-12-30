"""Automated checks for `academic-defense` (S1-13, owner: M2). Run it after every change of the layout:

    python skills/slide-slop/evals/academic_defense/verify_academic_defense.py

1. The three sample decks (one per `deck_type`): valid spec, dry-run, real .pptx, no warning, clean slides.
2. The deck with planted errors: it must not crash, and every planted error must be reported.
3. The kinds of slide that no sample uses: section divider, before/after, timeline.
4. Brand colour and logo; a school template with its own header, footer and dark cover.
5. The look: the part shown on the left edge and its link, one dark block at most, readable colours in the three palettes.
6. Every `composition` with content that fits it, in the three kinds of deck; what the builder says when it does not fit.
7. The five drawings, the places marked on a picture, the coloured signs of a formula, `emphasis`; the hints about a dull or an empty deck.
8. The numbers of two sample decks against `evals/slide-slop/sample_source.md` and `sample_results.csv`.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jsonschema
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.util import Inches

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCRIPTS = ROOT / "skills" / "slide-slop" / "scripts"
SAMPLES = ROOT / "evals" / "slide-slop"
OUT = ROOT / ".anti-slop" / "academic_defense_eval"
SCHEMA = json.loads((ROOT / "schemas" / "slide_spec.schema.json").read_text(encoding="utf-8"))
MATH = "{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath"
MIN_PT = 16  # chart labels, references and appendix tables; everything else is larger
ROLE_PT = {"title": 28, "section": 18}  # design, section 2

# What the planted deck must report: (slide or "deck", words of the warning).
PLANTED = [
    ("", "deck_type '' is missing or unknown"),
    ("slide 2", "field 'lead_message' does not exist in this style"),
    ("slide 2", "raw LaTeX left in text"),
    ("slide 3", "bullets overflows"),
    ("slide 3", "words, the limit is 90"),
    ("slide 3", "6 bullets, the limit is 5"),
    ("slide 4", "requires source_citation"),
    ("slide 4", "rows are NOT on the slide"),
    ("slide 4", "the main part allows 7x6"),
    ("slide 5", "every row needs 2 cells"),
    ("slide 5", "highlight_rows/bold_cells outside the table"),
    ("slide 6", "chart NOT on the slide"),
    ("slide 6", "the slide is empty"),
    ("slide 7", "chart needs `unit`"),
    ("slide 7", "bars differ by less than 2%"),
    ("slide 8", "formula is too large"),
    ("slide 8", "without source_citation"),
    ("slide 9", "formula NOT on the slide"),
    ("slide 10", "more block(s) of evidence NOT on the slide"),
    ("slide 10", "a marked box is on the slide"),
    ("slide 11", "needs every bullet as '**Label:** text'"),
    ("slide 11", "hint: content fills only"),
    ("slide 11", "hint: only 8 words under the title"),
    ("slide 9", "hint: formula without `symbols`"),
    ("slide 12", "columns NOT on the slide"),
    ("slide 13", "table without explanation"),
    ("slide 14", "timeline NOT on the slide"),
    ("slide 17", "a scatter point needs both `x` and `y`"),
    ("slide 17", "characters, the limit is 50"),
    ("slide 17", "subtitle is NOT on the slide"),
    ("slide 15", "the title is a question"),
    ("slide 15", "is not academic wording"),
    ("slide 13", "source ['7'] is only in the notes"),
    ("deck", "needs at least one appendix slide"),
    ("deck", "cited but not in the references slide: ['7', '9']"),
    ("deck", "in the references slide but never cited: ['1']"),
    ("deck", "no slide stands out"),
]


def load(name: str) -> dict:
    return json.loads((HERE / f"sample_{name}_spec.json").read_text(encoding="utf-8"))


def adapter(spec: dict, name: str, dry_run: bool = False) -> tuple[dict, Path]:
    """Run pptx_adapter.py the way the agent does. Returns its JSON answer and the .pptx path."""
    jsonschema.validate(instance=spec, schema=SCHEMA)
    spec_path, out = OUT / f"{name}.json", OUT / f"{name}.pptx"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    command = [sys.executable, str(SCRIPTS / "pptx_adapter.py"), "--spec", str(spec_path), "--out", str(out)]
    done = subprocess.run(command + ["--dry-run"] * dry_run, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise RuntimeError(f"pptx_adapter.py: {done.stderr.strip()[-600:]}")
    return json.loads(done.stdout), out


def real_warnings(answer: dict) -> list[str]:
    """Warnings about the content. A missing logo, template or presenter is normal: the samples name nobody."""
    return [w for w in answer["warnings"] if not any(word in w for word in ("template_pptx", "logo", "meta.presenter"))]


def frames(shape):
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for one in shape.shapes:
            yield from frames(one)
        return
    if shape.has_text_frame:
        yield shape.text_frame
    if shape.has_table:
        for row in shape.table.rows:
            for cell in row.cells:
                yield cell.text_frame


def look_at(path: Path, spec: dict) -> list[str]:
    """Read the .pptx back and list everything that breaks the design rules."""
    errors = []
    with zipfile.ZipFile(path) as package:
        if package.testzip():
            errors.append("file .pptx bị hỏng")
        for name in package.namelist():
            if re.match(r"ppt/(slides|charts)/[^/]+\.xml", name) and b"gradFill" in package.read(name):
                errors.append(f"{name}: có màu chuyển (gradient)")
    prs = Presentation(str(path))
    if len(prs.slides) != len(spec["slides"]):
        errors.append(f"có {len(prs.slides)} slide, cần {len(spec['slides'])}")
    titles = []
    for number, (slide, data) in enumerate(zip(prs.slides, spec["slides"]), start=1):
        say = lambda text: errors.append(f"slide {number}: {text}")  # noqa: B023, E731 (used at once)
        title = slide.shapes.title
        titles.append(title.text_frame.text.strip() if title is not None else "")
        if not titles[-1]:
            say("không có tiêu đề thật (title placeholder)")
        for shape in slide.shapes:
            right, bottom = shape.left + shape.width, shape.top + shape.height
            if min(shape.left, shape.top) < 0 or right > prs.slide_width + 9525 or bottom > prs.slide_height + 9525:
                say(f"'{shape.name}' nằm ngoài slide")
            drawing = shape.shape_type == MSO_SHAPE_TYPE.GROUP and shape.name != "Parts"
            if shape.shape_type is not None and (drawing or shape.has_chart or shape.has_table or shape._element.tag == qn("p:pic")):
                if not shape._element.xpath(".//p:cNvPr")[0].get("descr"):
                    say(f"'{shape.name}' thiếu mô tả thay thế (alt text)")
            for frame in frames(shape):
                for paragraph in frame.paragraphs:
                    if paragraph.text.lstrip().startswith(("• ", "- ")):
                        say(f"dấu đầu dòng gõ tay: '{paragraph.text[:30]}'")
                    for run in paragraph.runs:
                        if run.text.strip() and run.font.size is not None and run.font.size.pt < MIN_PT:
                            say(f"chữ {run.font.size.pt:g}pt: '{run.text[:30]}'")
                        if re.search(r"\\[a-zA-Z]+|\$[^\d\s]", run.text):
                            say(f"còn LaTeX dạng chữ: '{run.text[:30]}'")
        if data.get("math_latex") and not list(slide._element.iter(MATH)):
            say("công thức không sửa được trong PowerPoint")
        shown = "\n".join(frame.text for shape in slide.shapes for frame in frames(shape))
        citation = data.get("source_citation")
        if slide._element.xpath(".//a:fld[@type='slidenum']"):
            say("có số trang")
        if citation and citation in shown:
            say("có dòng nguồn trên slide")
        if citation and citation not in slide.notes_slide.notes_text_frame.text:
            say("nguồn không có trong ghi chú người nói")
        if len(data.get("images") or []) == 1 and data["images"][0].get("caption") and data["images"][0]["caption"] in shown:
            say("mô tả ảnh hiện trên slide")
        for text, least in ((data["title"], ROLE_PT["title"]), (data.get("section"), ROLE_PT["section"])):
            sizes = [run.font.size.pt for shape in slide.shapes for frame in frames(shape) if text and frame.text.strip() == text
                     for paragraph in frame.paragraphs for run in paragraph.runs if run.font.size is not None]
            if sizes and min(sizes) < least:
                say(f"'{text[:30]}' chỉ {min(sizes):g}pt, thấp nhất là {least}pt")
        if data.get("speaker_notes") and "[Nói]" not in slide.notes_slide.notes_text_frame.text:
            say("mất speaker_notes")
    errors += [f"tiêu đề trùng nhau: '{t}'" for t in {t for t in titles if titles.count(t) > 1}]
    return errors


def check_sample(name: str) -> list[str]:
    spec = load(name)
    plan, _ = adapter(spec, name, dry_run=True)
    answer, path = adapter(spec, name)
    errors = [f"cảnh báo không mong đợi: {w}" for w in real_warnings(answer)]
    if plan["status"] != "DRY_RUN" or len(plan.get("zone_plans") or []) != len(spec["slides"]):
        errors.append("--dry-run không trả về đủ zone_plans")
    if answer["layout_used"] != "academic_defense":
        errors.append(f"dựng bằng layout '{answer['layout_used']}'")
    return errors + look_at(path, spec)


def check_planted() -> list[str]:
    answer, path = adapter(load("planted_errors"), "planted_errors")
    Presentation(str(path))
    return [f"không báo lỗi đã cài: {where} {words}".strip() for where, words in PLANTED
            if not any(w.startswith(f"{where}:" if where else "") and words in w for w in answer["warnings"])]


def check_other_kinds() -> list[str]:
    spec = load("thesis_defense")
    spec["slides"][1:1] = [
        {"layout": "section_divider", "section": "1. Phần thử", "title": "Trang ngăn phần", "subtitle": "Câu giới thiệu phần này"},
        {"layout": "as_is_to_be", "title": "Trước và sau", "columns": [
            {"title": "Cách cũ", "bullets": ["Ý một của cách cũ, có thêm điều kiện", "Ý hai của cách cũ, có thêm lý do"]},
            {"title": "Cách mới", "bullets": ["Ý một của cách mới, có thêm điều kiện", "Ý hai của cách mới, có thêm lý do"]}]},
        {"layout": "milestone_timeline", "title": "Các mốc", "milestones": [
            {"date": f"Mốc {k}", "title": f"Việc {k}", "detail": f"Mô tả ngắn của việc {k}", "highlight": k == 3} for k in range(1, 5)],
         "bullets": ["**Căn cứ:** Lý do của các mốc", "**Hàm ý:** Điều rút ra từ các mốc"]}]
    for number, slide in enumerate(spec["slides"], start=1):
        slide["index"] = number
    answer, path = adapter(spec, "other_kinds")
    errors = [f"cảnh báo không mong đợi: {w}" for w in real_warnings(answer)] + look_at(path, spec)
    for number, slide in enumerate(list(Presentation(str(path)).slides)[1:4], start=2):
        shown = "\n".join(frame.text for shape in slide.shapes for frame in frames(shape))
        for text in re.findall(r'"(?:title|subtitle|detail|date)": "([^"]+)"', json.dumps(spec["slides"][number - 1], ensure_ascii=False)):
            if text not in shown:
                errors.append(f"slide {number}: thiếu chữ '{text}'")
    return errors


def bar(master, top: float, height: float) -> None:
    """A coloured bar across the slide, like the header and footer of a school template."""
    shape = etree.fromstring(
        '<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<p:nvSpPr><p:cNvPr id="{9000 + int(top * 10)}" name="Bar"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="{Inches(top)}"/>'
        f'<a:ext cx="{Inches(13.333)}" cy="{Inches(height)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '<a:solidFill><a:srgbClr val="1B4F72"/></a:solidFill></p:spPr></p:sp>')
    master.shapes._spTree.insert(2, shape)


def check_brand() -> list[str]:
    logo = OUT / "logo.png"
    Image.new("RGBA", (360, 100), (122, 31, 61, 255)).save(logo, dpi=(300, 300))
    spec = load("thesis_defense")
    spec["brand"] = {"logo_path": str(logo), "logo_position": "top_right", "palette_override": {"accent": "#7A1F3D"},
                     "show_page_number": True, "show_source_line": True}  # both do nothing here: this style has no footer
    answer, path = adapter(spec, "brand")
    errors = real_warnings(answer) + look_at(path, spec)
    if not all(any(s._element.tag == qn("p:pic") for s in slide.shapes) for slide in Presentation(str(path)).slides):
        errors.append("có slide thiếu logo")
    with zipfile.ZipFile(path) as package:
        if b"7A1F3D" not in package.read("ppt/slides/slide8.xml") or b"7A1F3D" not in package.read("ppt/theme/theme1.xml"):
            errors.append("màu thương hiệu không được dùng")
    return errors


def check_template() -> list[str]:
    """A school template: header and footer bars on the master, a dark cover, and one sample slide to throw away."""
    template, merged = OUT / "template.pptx", OUT / "template_merged.json"
    school = Presentation()
    school.slide_width, school.slide_height = Inches(13.333), Inches(7.5)
    bar(school.slide_master, 0, 0.8)
    bar(school.slide_master, 7.1, 0.4)
    cover = school.slide_layouts[0].background.fill
    cover.solid()
    cover.fore_color.rgb = RGBColor(0x12, 0x35, 0x52)
    school.slides.add_slide(school.slide_layouts[0]).shapes.title.text = "SLIDE MẪU CŨ"
    school.save(str(template))

    spec, base = load("thesis_defense"), OUT / "template_base.json"
    base.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPTS / "extract_template.py"), "--input", str(template), "--mode", "hybrid", "--out-dir",
                    str(OUT / "template_assets"), "--out-profile", str(OUT / "template_profile.json"), "--inject-spec", str(base),
                    "--out-spec", str(merged)], check=True, capture_output=True)
    spec = json.loads(merged.read_text(encoding="utf-8"))
    answer, path = adapter(spec, "template")
    said = [w for w in real_warnings(answer) if "does not fit this content" not in w]  # the frame of the school leaves less room: another composition is right
    errors, prs = said + look_at(path, spec), Presentation(str(path))
    if "SLIDE MẪU CŨ" in "".join(f.text for slide in prs.slides for s in slide.shapes for f in frames(s)):
        errors.append("slide mẫu cũ của template còn sót lại")
    if prs.slides[0].slide_layout != prs.slide_layouts[0] or prs.slides[0].shapes.title.text_frame.paragraphs[0].runs[0].font.color.rgb != RGBColor(255, 255, 255):
        errors.append("bìa không dùng trang bìa của template, hoặc chữ tối trên nền tối")
    errors += [f"slide {n}: '{s.name}' đè lên dải màu của template" for n, slide in enumerate(prs.slides, start=1) if n > 1
               for s in slide.shapes if s.top < Inches(0.8) or s.top + s.height > Inches(7.1)]
    return errors


def fill_of(shape) -> str:
    found = shape._element.xpath("./p:spPr/a:solidFill/a:srgbClr/@val")
    return found[0] if found else ""


def check_look() -> list[str]:
    sys.path[:0] = [str(SCRIPTS), str(SCRIPTS.parent / "layouts")]
    from academic_defense import _luminance, full_palette
    import yaml
    style = yaml.safe_load((SCRIPTS.parent / "styles" / "academic-defense.yaml").read_text(encoding="utf-8"))
    errors = []
    for kind, art in style["deck_types"].items():
        palette = full_palette({**style["palette"], **(art.get("palette") or {})})
        inks = ("accent", "explain", "limit", "muted")
        for words, ground in (("text", "surface"), *(("text", f"{role}_{shade}") for role in ("accent", "explain", "limit") for shade in ("tint", "mid")),
                              *((ink, dark) for ink in ("on_accent", "on_accent_soft", "key", "key_explain", "key_limit") for dark in ("accent", "accent_deep")),
                              ("on_highlight", "highlight"), ("text", "highlight_tint"), ("on_accent", "muted"), ("muted", "accent_tint"),
                              *((ink, ground) for ink in inks for ground in (f"{ink}_tint", "surface", "background"))):
            light, dark = sorted((_luminance(palette[words]), _luminance(palette[ground])), reverse=True)
            if (light + 0.05) / (dark + 0.05) < 4.5:
                errors.append(f"{kind}: chữ {words} trên nền {ground}: tương phản dưới 4.5")
    palette = full_palette(style["palette"])
    spec, accent = load("thesis_defense"), palette["accent"].lstrip("#")
    _, path = adapter(spec, "look")
    slides = list(Presentation(str(path)).slides)
    first = {}
    for slide, data in zip(slides, spec["slides"]):
        first.setdefault("PL" if data.get("is_appendix") else (data.get("section") or "")[:1], slide.slide_id)
    for number, (slide, data) in enumerate(zip(slides, spec["slides"]), start=1):
        rails = [shape for shape in slide.shapes if shape.name == "Parts"]
        if data["layout"] in ("cover", "toc", "closing"):
            errors += [f"slide {number}: không cần gáy phần"] * bool(rails)
            continue
        cells = list(rails[0].shapes) if rails else []
        dark = [cell.text_frame.text for cell in cells if fill_of(cell) == palette["highlight"].lstrip("#")]
        wanted = [] if data["layout"] == "references" else ["PL" if data.get("is_appendix") else data["section"][:1]]
        if dark != wanted:
            errors.append(f"slide {number}: gáy phần đang tô {dark}, cần {wanted}")
        for cell in cells:
            target = cell.click_action.target_slide
            if (target.slide_id if target is not None else slide.slide_id) != first[cell.text_frame.text]:
                errors.append(f"slide {number}: ô '{cell.text_frame.text}' không dẫn tới slide đầu của phần đó")
        blocks = [shape.name for shape in slide.shapes if fill_of(shape) == accent]
        if len(blocks) > 1:
            errors.append(f"slide {number}: {len(blocks)} khối đậm, chỉ được 1")
    return errors


def drawings() -> dict[str, dict]:
    """The five drawings, with small numbers that only test the builder."""
    return {
        "distributions": {"unit": "x", "note": "Test", "marker": {"x": 4, "label": "x = 4"},
                          "curves": [{"label": "A", "mean": 0, "sd": 2, "weight": 0.5}, {"label": "B", "mean": 5, "sd": 2, "weight": 0.5, "highlight": True}]},
        "exchange": {"blocks": [{"name": "One", "detail": ["reads the data"], "input": "data"}, {"name": "Two", "detail": "predicts", "output": "answer", "highlight": True}],
                     "links": [{"from": 0, "to": 1, "label": "state"}]},
        "grid": {"rows": ["a", "b"], "columns": ["1", "2", "3"], "cells": [[1, None, 3], [None, 5, 6]], "legend": {"observed": "seen", "missing": "missing"}},
        "shift": {"labels": ["a", "b", "c"], "before": {"label": "Before", "values": [0, 1, 0]}, "after": {"label": "After", "values": [0.1, 0.7, 0.2]}},
        "proportion": {"unit": "%", "parts": [{"label": "Training", "value": 70}, {"label": "Validation", "value": 15}, {"label": "Test", "value": 15, "highlight": True}]}}


def check_compositions() -> list[str]:
    """The same content in every composition that can hold it. The words and numbers come from the samples."""
    base, errors, looks = load("research_talk"), [], {}
    cover, number, points, _, formula, table, chart, ending = base["slides"][:8]
    halves = {"layout": "as_is_to_be", "section": points["section"], "columns": [
        {"title": pair[2:].split(":**")[0], "bullets": [pair.split(":** ")[1]]} for pair in points["bullets"][:2]]}
    asked = [(table, "margin"), (chart, "spotlight"), (table, "full"), (chart, "cards"), (points, "ledger"), (ending, "statement"), (points, "pillars"),
             (halves, "versus"), (halves, "cards"), (chart, "margin"), (number, "spotlight"), (points, "cards"), (chart, "full"), (table, "spotlight"),
             (formula, "anatomy"), (formula, "blackboard"), (points, "stairs"), (points, "bento"), (table, "bento"), (number, "bento")]
    sys.path[:0] = [str(SCRIPTS.parent / "layouts")]
    from academic_defense import COMPOSITIONS
    errors += [f"bố cục '{name}' chưa được thử" for name in set(COMPOSITIONS) - {name for _, name in asked}]
    for kind in ("thesis_defense", "research_talk", "paper_review"):
        spec = {**base, "deck_type": kind, "slides": [cover]}
        for k, (data, name) in enumerate(asked, start=1):
            slide = {**data, "composition": name, "title": f"{name} {k}"}
            slide.pop("title_kind", None)
            if data is ending:
                slide["bullets"] = ending["bullets"][:3]
            if (data, name) == (chart, "spotlight"):
                slide["bullets"] = chart["bullets"][1:]
            spec["slides"].append(slide)
        spec["slides"] += [{**points, "composition": "margin", "title": "Sai loại"}, *base["slides"][8:]]
        spec["slides"] = [{**slide, "index": k} for k, slide in enumerate(spec["slides"], start=1)]
        answer, path = adapter(spec, f"compositions_{kind}")
        said = [w for w in real_warnings(answer) if "hint:" not in w and "appendix" not in w]
        wrong = [w for w in said if "does not exist for this content" in w]
        errors += [f"{kind}: {w}" for w in said if w not in wrong] + [f"{kind}: {e}" for e in look_at(path, spec)]
        if len(wrong) != 1:
            errors.append(f"{kind}: không báo bố cục sai loại nội dung")
        slides = list(Presentation(str(path)).slides)
        looks[kind] = [tuple(sorted((s.left, s.top, s.width, s.height, fill_of(s)) for s in slides[k].shapes)) for k in (0, 6)]
        shapes = [tuple(sorted((s.left, s.top, s.width, s.height) for s in slide.shapes)) for slide in slides[1:len(asked) + 1]]
        if len(set(shapes)) != len(shapes):
            errors.append(f"{kind}: hai bố cục khác tên nhưng vẽ giống nhau")
    if len({look[0] for look in looks.values()}) != 3 or len({look[1] for look in looks.values()}) < 2:
        errors.append("ba kiểu slide trông giống nhau")
    return errors


def check_drawings() -> list[str]:
    """Drawings, marks, coloured signs and `emphasis` reach the slide; a wrong value is reported and never stops the deck."""
    picture = OUT / "marks.png"
    Image.new("RGB", (1600, 1100), (225, 225, 225)).save(picture)
    base, errors = load("research_talk"), []
    points, formula, notes = base["slides"][2], base["slides"][4], ["**One:** The first place on the picture", "**Two:** The second place on the picture"]
    slide = {"layout": "two_col", "section": points["section"], "bullets": notes, "source_citation": "Paper, Section 9"}
    image = {"images": [{"path": str(picture), "caption": "A grey test picture"}]}
    slides = [base["slides"][0], *({**slide, "title": f"Drawing {kind}", "illustration": {"type": kind, **data}} for kind, data in drawings().items()),
              {**slide, **image, "title": "Marks", "marks": [{"x": 0.2, "y": 0.3}, {"x": 0.8, "y": 0.6}]},
              {**formula, "title": "Signs"}, {**points, "title": "Emphasis", "emphasis": 2},
              {**slide, "title": "Wrong drawing", "illustration": {"type": "pie"}}, {**slide, "title": "Wrong data", "illustration": {"type": "grid", "rows": ["a"]}},
              {**slide, **image, "title": "Wrong marks", "marks": [{"x": 0.2, "y": 0.3}]}, {**points, "title": "Wrong emphasis", "emphasis": 9}]
    spec = {**base, "slides": [{**data, "index": k} for k, data in enumerate(slides, start=1)]}
    answer, path = adapter(spec, "drawings")
    planted = {10: "illustration 'pie' NOT on the slide", 11: "grid needs `rows`", 12: "`marks` needs one", 13: "emphasis 9"}
    errors += [f"không báo: slide {n} {words}" for n, words in planted.items() if not any(w.startswith(f"slide {n}:") and words in w for w in answer["warnings"])]
    errors += [w for w in real_warnings(answer) if "hint:" not in w and "references" not in w and not any(w.startswith(f"slide {n}:") for n in planted)]
    errors += look_at(path, spec)
    built = list(Presentation(str(path)).slides)
    errors += [f"slide {n}: thiếu hình minh họa" for n in range(2, 7) if not any(s.name == "Illustration" for s in built[n - 1].shapes)]
    shown = [frame.text.strip() for s in built[6].shapes for frame in frames(s)]
    if not {"1", "2"} <= set(shown):
        errors.append("slide 7: thiếu số đánh trên hình")
    inks = {run.get("val") for math in built[7]._element.iter(MATH) for run in math.iter(qn("a:srgbClr"))}
    if len(inks) < 4:  # three signs and the plain colour
        errors.append(f"slide 8: ký hiệu không được tô màu ({len(inks)} màu)")
    accent = fill_of(next(s for s in built[7].shapes if s.width > Inches(13)))
    dark = [frame.text for s in built[8].shapes if fill_of(s) == accent for frame in frames(s)]
    if not any(text.startswith("Cost") for text in dark):
        errors.append(f"slide 9: `emphasis` không tạo khối đậm cho ý thứ hai: {dark}")
    return errors


def check_rhythm() -> list[str]:
    """A dull deck and an empty slide are reported, so the agent changes them."""
    base = load("research_talk")
    table, formula = base["slides"][5], base["slides"][4]
    slides = [base["slides"][0], *({**table, "composition": "margin", "title": f"Table {k}"} for k in range(1, 7)), {**table, "title": "Short", "bullets": ["**Result:** Yes"]},
              *({**formula, "composition": "blackboard", "title": f"Formula {k}"} for k in range(1, 4)), *base["slides"][8:]]
    words = [base["slides"][0], *({**base["slides"][2], "title": f"Words {k}"} for k in range(1, 9)), *base["slides"][8:]]
    expected = {"rhythm": (slides, ("have the same composition (margin)", "mostly white slides in a row", "use full or margin", "are both dark", "main slides show a formula")),
                "words": (words, ("main slides are text only", "no slide stands out"))}
    errors = []
    for name, (chosen, hints) in expected.items():
        answer, _ = adapter({**base, "slides": [{**data, "index": k} for k, data in enumerate(chosen, start=1)]}, name)
        errors += [f"không gợi ý: {hint}" for hint in hints if not any(hint in w for w in answer["warnings"])]
    return errors


def check_numbers() -> list[str]:
    source = SAMPLES / "sample_source.md"
    text, errors = source.read_text(encoding="utf-8").replace(",", ""), []
    with open(SAMPLES / "sample_results.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            errors += [f"sample_results.csv: {row['metric']} = {row[k]} không có trong sample_source.md"
                       for k in list(row)[3:] if row[k] and not re.search(rf"(?<![\d.]){re.escape(row[k])}(?![\d.]*\d)", text)]
    sys.path.insert(0, str(SCRIPTS))
    from check_anti_fabrication import run_audit
    for name in ("thesis_defense", "research_talk"):
        report = run_audit(spec_path=str(HERE / f"sample_{name}_spec.json"), source_path=str(source),
                           evidence_path=str(SAMPLES / "sample_results.csv"), plan_path=None, pptx_path=None, final=True)
        errors += [f"{name}, {f['location']}: {f['message']}" for f in report["findings"] if f["severity"] == "CRITICAL"]
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [
        ("Mẫu thesis_defense: đúng schema, không cảnh báo, slide sạch", lambda: check_sample("thesis_defense")),
        ("Mẫu research_talk: đúng schema, không cảnh báo, slide sạch", lambda: check_sample("research_talk")),
        ("Mẫu paper_review: đúng schema, không cảnh báo, slide sạch", lambda: check_sample("paper_review")),
        (f"Slide cài sẵn lỗi: báo đủ {len(PLANTED)} lỗi", check_planted),
        ("Trang ngăn phần, trước/sau, mốc thời gian: vẽ đủ chữ, không cảnh báo", check_other_kinds),
        ("Màu và logo của trường; không có số trang, dòng nguồn dù có yêu cầu", check_brand),
        ("Template .pptx của trường: giữ nền, tránh dải màu, bỏ slide mẫu cũ", check_template),
        ("Giao diện: gáy phần đúng chỗ và bấm được, một khối đậm mỗi slide, màu đủ tương phản", check_look),
        ("Mười hai bố cục (composition) ở cả ba kiểu slide: vẽ được, không cảnh báo, ba kiểu khác nhau", check_compositions),
        ("Năm loại hình minh họa, số đánh trên hình, ký hiệu tô màu, emphasis; dữ liệu sai thì báo", check_drawings),
        ("Bộ slide đơn điệu hoặc nhiều công thức: có gợi ý sửa", check_rhythm),
        ("Số trên slide khớp sample_source.md và sample_results.csv", check_numbers),
    ]
    def run(check) -> list[str]:
        try:
            return check()
        except Exception as error:  # one broken case must not hide the others
            return [f"{type(error).__name__}: {error}"]

    failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:  # every case writes its own files
        results = list(pool.map(run, [check for _, check in cases]))
    for (name, _), errors in zip(cases, results):
        failed += bool(errors)
        print(f"[{'FAIL' if errors else 'PASS'}] {name}")
        for text in errors:
            print(f"       - {text}")
    print(f"\n{len(cases) - failed}/{len(cases)} đạt. File đã dựng: {OUT.relative_to(ROOT).as_posix()}/")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
