"""Focused evals for formula mapping (render_math_png + formula_mapper + PPTX/HTML/Canva wiring)."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
for _p in (
    str(ROOT),
    str(ROOT / "skills" / "slide-slop" / "scripts"),
    str(ROOT / "skills" / "slide-slop" / "layouts"),
    str(ROOT / "skills" / "slide-slop" / "html"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import formula_mapper as fm  # noqa: E402
import render_math_png as rmp  # noqa: E402
import pptx_adapter as pa  # noqa: E402
import html_adapter as ha  # noqa: E402
import canva_bridge as cb  # noqa: E402


def _sample_spec() -> dict:
    return {
        "style_id": "standard-clean",
        "aspect_ratio": "16:9",
        "language": "vi",
        "meta": {
            "title": "Báo cáo công thức",
            "subtitle": "Kiểm thử ánh xạ công thức",
            "presenter": "Nhóm KT",
            "date_stamp": "2026-12-30",
        },
        "template": {
            "source": "canva_design",
            "canva_design_id": "D_TEST_MATH",
            "surface_mode": "light",
        },
        "slides": [
            {
                "index": 1,
                "layout": "cover",
                "title": "Báo cáo công thức",
                "subtitle": "Kiểm thử ánh xạ công thức",
            },
            {
                "index": 2,
                "title": "Mật độ và ngưỡng",
                "bullets": [
                    "Quá tải: So mật độ ρt = Ct/A với ngưỡng θ = 0,5.",
                    "Tăng đột biến: Rt = (C̃t − C̃t−W) / C̃t−W ≥ θ.",
                    "Công thức độc lập: 1×10⁻⁵.",
                ],
                "source_citation": "Nguồn: Nhóm KT",
            },
            {
                "index": 3,
                "title": "Khối công thức tường minh",
                "math_latex": r"\frac{1}{N}\sum_{i=1}^{N}|C_i - \hat{C}_i|",
                "bullets": ["Chỉ số MAE dùng để đánh giá."],
                "source_citation": "Nguồn: Nhóm KT",
            },
            {
                "index": 4,
                "title": "Bảng kèm công thức",
                "bullets": ["Mật độ ρ = C/A theo diện tích."],
                "table": {
                    "headers": ["Tham số", "Giá trị"],
                    "rows": [["A", "100 m²"], ["α", "0,5"]],
                },
                "source_citation": "Nguồn: Nhóm KT",
            },
        ],
    }


def test_render_math_png() -> tuple[int, int, list[str]]:
    passed = 0
    total = 0
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            failures.append("render_math_png: " + msg)

    # Formula mapper must stay pinned to Minh's render_math_png setup (dejavuserif, 300 DPI).
    check(
        fm.DEFAULT_FONTSET == rmp.MATH_FONT == "dejavuserif"
        and fm.DEFAULT_DPI == rmp.DPI == 300
        and fm.SAFE_MATH_FONTSETS == ("dejavuserif",),
        f"mapper drifted from Minh font setup: {fm.DEFAULT_FONTSET}, {fm.DEFAULT_DPI}, {fm.SAFE_MATH_FONTSETS}",
    )

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        out1 = td_path / "rho.png"
        meta = fm.render_formula_png(r"\rho_t = C_t/A \geq \theta", out1)
        check(out1.exists() and out1.stat().st_size > 0, "PNG file was not written")
        check(meta["dpi"] == 300 and meta["transparent"] is True, f"bad meta dpi/transparent: {meta}")
        check(meta.get("fontset") == "dejavuserif", f"fontset not reported from Minh setup: {meta}")
        check(meta["width"] > 0 and meta["height"] > 0, f"bad dimensions: {meta}")
        im = Image.open(out1)
        check(im.mode == "RGBA", f"expected RGBA, got {im.mode}")
        alpha_extrema = im.getchannel("A").getextrema()
        check(alpha_extrema[0] == 0 and alpha_extrema[1] > 0, f"image is not transparent: {alpha_extrema}")
        dpi_info = im.info.get("dpi")
        check(bool(dpi_info) and abs(float(dpi_info[0]) - 300.0) <= 1.0, f"PNG dpi info mismatch: {dpi_info}")

        # Vietnamese glyphs must render through Minh's dejavuserif setup (never a cm/stix fallback).
        out_vn = td_path / "vietnamese.png"
        meta_vn = fm.render_formula_png(r"\text{Mật độ} = C_t/A", out_vn)
        im_vn = Image.open(out_vn)
        check(
            out_vn.exists() and im_vn.mode == "RGBA" and im_vn.getchannel("A").getextrema()[1] > 0,
            "Vietnamese formula did not render via Minh's font setup",
        )
        check(meta_vn.get("fontset") == "dejavuserif" and meta_vn["dpi"] == 300, f"bad VN meta: {meta_vn}")

        # Multi-line formulas stack vertically into one PNG.
        out2 = td_path / "stack.png"
        meta2 = fm.render_formula_png("a = b\nc = d", out2)
        check(meta2["height"] > meta["height"], f"stacked height {meta2['height']} not > single {meta['height']}")
        check(meta2["lines"] == ["a = b", "c = d"], f"unexpected lines: {meta2['lines']}")

        # Invalid formula must raise and not leave a partial file.
        bad_out = td_path / "bad.png"
        raised = False
        try:
            fm.render_formula_png(r"\frac{1", bad_out)
        except Exception:
            raised = True
        check(raised and not bad_out.exists(), "invalid formula did not fail cleanly")

        # Option validation (fontset/DPI are pinned to Minh's renderer).
        for kwargs in ({"dpi": 10}, {"dpi": 150}, {"fontset": "unknown"}, {"fontset": "cm"}, {"color": "not-a-color"}):
            bad = False
            try:
                fm.render_formula_png("x = 1", td_path / "opt.png", **kwargs)
            except ValueError:
                bad = True
            check(bad, f"invalid options not rejected: {kwargs}")

        # Upstream CLI smoke (--latex / OMML + PNG).
        cli_out = td_path / "cli.png"
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills" / "slide-slop" / "scripts" / "render_math_png.py"),
                "--latex",
                r"\sigma = 15 \mathrm{px}",
                "--out",
                str(cli_out),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        ok_cli = proc.returncode == 0 and cli_out.exists()
        if ok_cli:
            try:
                cli_meta = json.loads(proc.stdout)
                ok_cli = cli_meta.get("dpi") == 300 and cli_meta.get("width_px", 0) > 0
            except Exception:
                ok_cli = False
        check(ok_cli, f"CLI failed rc={proc.returncode} stderr={proc.stderr[:200]}")

    return passed, total, failures


def test_formula_mapper_api() -> tuple[int, int, list[str]]:
    passed = 0
    total = 0
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            failures.append("formula_mapper: " + msg)

    # Unicode -> mathtext LaTeX conversions from real report formulas.
    expected_latex = {
        "ρt = Ct/A": r"\rho_{t} = C_{t}/A",
        "Rt = (C̃t − C̃t−W) / C̃t−W ≥ θ": r"R_{t} = (\tilde{C}_{t} - \tilde{C}_{t-W}) / \tilde{C}_{t-W} \geq \theta",
        "MAE = (1/N)Σ|Ci − Ĉi|": r"\mathrm{MAE} = (1/N)\sum |C_{i} - \hat{C}_{i}|",
        "RMSE = √[(1/N)Σ(Ci − Ĉi)²]": r"\mathrm{RMSE} = \sqrt{(1/N)\sum (C_{i} - \hat{C}_{i})^{2}}",
        "σ = 15 px": r"\sigma = 15 \mathrm{px}",
        "1×10⁻⁵": r"1\times 10^{-5}",
    }
    for src, exp in expected_latex.items():
        got = fm.unicode_math_to_latex(src)
        check(got == exp, f"unicode_math_to_latex({src!r}) = {got!r}, expected {exp!r}")

    # Inline extraction removes formula text but preserves readable prose marker.
    cleaned, spans = fm.extract_inline_formulas("Quá tải: So mật độ ρt = Ct/A với ngưỡng.")
    check(len(spans) == 1 and spans[0]["original"] == "ρt = Ct/A", f"extract spans failed: {spans}")
    check(cleaned == "Quá tải: So mật độ … với ngưỡng.", f"cleaned prose mismatch: {cleaned!r}")

    cleaned_conn, spans_conn = fm.extract_inline_formulas(
        "Tăng đột biến: Rt = (C̃t − C̃t−W) / C̃t−W ≥ θ và C̃t−W ≥ Cmin → nâng thêm 1 bậc."
    )
    check(len(spans_conn) == 2, f"connected formulas count={len(spans_conn)}")
    check(cleaned_conn == "Tăng đột biến: … → nâng thêm 1 bậc.", f"connected cleaned={cleaned_conn!r}")

    cleaned_only, spans_only = fm.extract_inline_formulas("ρ = C/A")
    check(len(spans_only) == 1 and cleaned_only == "", f"formula-only bullet not cleared: {cleaned_only!r}")

    cleaned_raw, spans_raw = fm.extract_inline_formulas("Công thức: $E = mc^2$ đơn giản.")
    check(len(spans_raw) == 1 and spans_raw[0]["kind"] == "raw_latex", f"raw latex span failed: {spans_raw}")
    check("E = mc" not in cleaned_raw and "…" in cleaned_raw, f"raw latex not removed: {cleaned_raw!r}")

    # Full spec mapping.
    spec = _sample_spec()
    original_dump = json.dumps(spec, ensure_ascii=False, sort_keys=True)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        res = fm.map_slide_spec_math(spec, out_dir=td_path, render=True, detect_inline=True)
        check(json.dumps(spec, ensure_ascii=False, sort_keys=True) == original_dump, "input spec was mutated")
        check(res["warnings"] == [], f"unexpected warnings: {res['warnings']}")
        assets = res["math_assets"]
        check(len(assets) >= 3, f"expected >=3 math assets (slides 2,3,4), got {len(assets)}")
        check(all(Path(a["path"]).exists() and Path(a["path"]).stat().st_size > 0 for a in assets), "asset PNG missing")
        check(fm.collect_visible_formula_spans(res["spec"]) == [], "unmapped formula spans remain after mapping")
        s2 = res["spec"]["slides"][1]
        check(bool(s2.get("math_png_path")) and bool(s2.get("math_latex")), "slide 2 math path/latex not set")
        check(all("ρ" not in b and "Σ" not in b for b in s2.get("bullets") or []), "formula glyph still in bullets")
        s3 = res["spec"]["slides"][2]
        check(bool(s3.get("math_png_path")) and Path(s3["math_png_path"]).exists(), "explicit math_latex not rendered")
        check(s3.get("math_latex") == r"\frac{1}{N}\sum_{i=1}^{N}|C_i - \hat{C}_i|", f"explicit latex changed: {s3.get('math_latex')}")

        # Reuse cached PNGs on second run.
        res2 = fm.map_slide_spec_math(res["spec"], out_dir=td_path, render=True, detect_inline=True)
        check(res2["rendered"] == 0 and len(res2["math_assets"]) == len(assets), "existing math PNGs were not reused")
        check(all(a.get("reused") is True for a in res2["math_assets"]), "reused flags not set on second run")

    # render=False plans deterministic paths without writing files.
    with tempfile.TemporaryDirectory() as td2:
        td2_path = Path(td2)
        planned = fm.map_slide_spec_math(_sample_spec(), out_dir=td2_path, render=False, detect_inline=True)
        check(planned["rendered"] == 0 and len(planned["math_assets"]) >= 3, "planned mapping did not produce assets")
        check(list(td2_path.glob("*.png")) == [], "render=False wrote PNG files")
        check(all(a.get("planned") is True for a in planned["math_assets"]), "planned flag missing")

    # Rendering failure restores original bullets and reports warning.
    fail_spec = {
        "slides": [
            {
                "index": 1,
                "title": "Lỗi công thức",
                "math_latex": r"\frac{1",
                "bullets": ["Giá trị ρ = C/A."],
            }
        ]
    }
    with tempfile.TemporaryDirectory() as td3:
        failed = fm.map_slide_spec_math(fail_spec, out_dir=Path(td3), render=True, detect_inline=True)
        check(bool(failed["warnings"]) and "failed to render" in failed["warnings"][0], f"missing failure warning: {failed['warnings']}")
        check(failed["spec"]["slides"][0]["bullets"] == ["Giá trị ρ = C/A."], "bullets not restored after failure")
        check(not failed["spec"]["slides"][0].get("math_png_path"), "broken math_png_path should not be attached")

    # CLI smoke.
    with tempfile.TemporaryDirectory() as td4:
        td4_path = Path(td4)
        spec_p = td4_path / "spec.json"
        out_p = td4_path / "mapped.json"
        spec_p.write_text(json.dumps(_sample_spec(), ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills" / "slide-slop" / "scripts" / "formula_mapper.py"),
                "map-spec",
                "--spec",
                str(spec_p),
                "--out",
                str(out_p),
                "--out-dir",
                str(td4_path / "math"),
                "--json",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        ok_cli = proc.returncode == 0 and out_p.exists()
        if ok_cli:
            try:
                summary = json.loads(proc.stdout)
                ok_cli = summary.get("rendered", 0) >= 3 and summary.get("warnings") == []
            except Exception:
                ok_cli = False
        check(ok_cli, f"CLI failed rc={proc.returncode} stderr={proc.stderr[:200]}")

    return passed, total, failures


def test_pptx_html_integration() -> tuple[int, int, list[str]]:
    passed = 0
    total = 0
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            failures.append("adapters: " + msg)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        math_dir = td_path / "math"
        out_pptx = td_path / "deck.pptx"
        res = pa.build_pptx(_sample_spec(), out_path=str(out_pptx), math_out_dir=math_dir)
        check(res["status"] == "SAVED" and out_pptx.exists() and out_pptx.stat().st_size > 0, f"pptx not saved: {res}")
        check(len(res.get("math_assets") or []) >= 3, f"pptx math_assets={len(res.get('math_assets') or [])}")
        math_warnings = [w for w in res["warnings"] if "math_png_path" in w or "math_latex" in w]
        check(not math_warnings, f"unrendered math warnings: {math_warnings}")

        from pptx import Presentation

        prs = Presentation(str(out_pptx))
        check(len(prs.slides) == 4, f"pptx slide count={len(prs.slides)}")

        def _slide_stats(slide) -> tuple[int, list[str], bool]:
            pics = 0
            tables = 0
            texts: list[str] = []
            for sh in slide.shapes:
                if sh.shape_type == 13:
                    pics += 1
                if getattr(sh, "has_table", False):
                    tables += 1
                if getattr(sh, "has_text_frame", False):
                    texts.append(sh.text_frame.text)
            return pics, texts, bool(tables)

        pics2, texts2, _ = _slide_stats(prs.slides[1])
        check(pics2 >= 1, f"slide 2 missing math picture (pics={pics2})")
        joined2 = "\n".join(texts2)
        check(all(g not in joined2 for g in ("ρ", "Σ", "√", "Ĉ", "ĝ")), f"slide 2 formula glyph in text: {joined2[:200]}")

        pics3, _, _ = _slide_stats(prs.slides[2])
        check(pics3 >= 1, f"slide 3 explicit math picture missing (pics={pics3})")

        pics4, texts4, has_table = _slide_stats(prs.slides[3])
        check(pics4 >= 1 and has_table, f"slide 4 should render math picture + table (pics={pics4}, table={has_table})")
        check("ρ" not in "\n".join(texts4), "slide 4 formula glyph remained in text")

        # HTML preview embeds math PNGs.
        out_html = td_path / "preview.html"
        out_notes = td_path / "speaker_notes.md"
        prev = ha.build_preview(
            _sample_spec(),
            out_html=out_html,
            out_notes=out_notes,
            math_out_dir=td_path / "html_math",
        )
        html = out_html.read_text(encoding="utf-8")
        check(prev["status"] == "SAVED" and prev["math_warnings"] == [], f"html preview warnings: {prev['math_warnings']}")
        check(html.count('class="math-img"') == len(prev["math_assets"]) >= 3, "embedded math image count mismatch")
        check(html.count('class="math-missing"') == 0, "unexpected math-missing block")
        visible_html = __import__("re").sub(r'data:image/[^"\']+', "", html)
        check(all(g not in visible_html for g in ("ρ", "Σ", "√", "Ĉ", "ĉ")), "formula glyph leaked into visible HTML text")
        check(out_notes.exists() and out_notes.stat().st_size > 0, "speaker_notes.md not written")

        missing_block = ha._math_block_html({"math_png_path": "missing/nope.png"}, 1)
        check('class="math-missing"' in missing_block, f"missing math placeholder not rendered: {missing_block}")

    return passed, total, failures


def _style_formula_spec(style_id: str, *, corporate: bool = False) -> dict:
    spec = _sample_spec()
    spec["style_id"] = style_id
    default_layout = "statement" if style_id == "western-keynote" else "bullets"
    for sl in spec["slides"]:
        if sl.get("layout") == "cover":
            sl["speaker_notes"] = "Ghi chú mở đầu: nêu bối cảnh báo cáo."
            continue
        if sl.get("index") in {2, 3, 4}:
            sl["layout"] = default_layout
            sl["speaker_notes"] = f"Ghi chú giải thích công thức slide {sl['index']}."
    if corporate:
        spec["brand"] = {"corporate_theme": "enterprise-minimal-light"}
    return spec


def test_all_styles_formula_rendering() -> tuple[int, int, list[str]]:
    """Every active style must render mapped formulas in PPTX + HTML via Minh's setup."""
    passed = 0
    total = 0
    failures: list[str] = []
    formula_glyphs = ("ρ", "Σ", "√", "Ĉ", "ĉ", "θ")

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            failures.append("all_styles: " + msg)

    from pptx import Presentation
    import re as _re

    cases = [
        ("standard-clean", False, 0),
        ("academic-defense", False, 1),  # OMML equations in AlternateContent + PNG fallback
        ("jp-corporate", False, 0),
        ("consulting-mbb", False, 0),
        ("western-keynote", False, 0),
        ("western-keynote", True, 0),  # corporate enterprise profile
    ]
    for style_id, corporate, expect_omml in cases:
        tag = f"{style_id}{' corporate' if corporate else ''}"
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            spec = _style_formula_spec(style_id, corporate=corporate)
            out_pptx = td_path / "deck.pptx"
            res = pa.build_pptx(spec, out_path=str(out_pptx), math_out_dir=td_path / "math")
            check(res["status"] == "SAVED" and out_pptx.exists(), f"{tag}: pptx not saved: {res}")
            math_warnings = [
                w for w in res["warnings"]
                if "kept as a picture, not editable" not in w.lower()
                and "hint: formula without `symbols`" not in w.lower()
                and ("math_png_path" in w or "math_latex" in w or "formula" in w.lower())
            ]
            check(not math_warnings, f"{tag}: formula warnings: {math_warnings}")
            assets = res.get("math_assets") or []
            check(len(assets) >= 3, f"{tag}: expected >=3 math assets, got {len(assets)}")
            check(
                all(a.get("dpi") == 300 and a.get("fontset") == "dejavuserif" for a in assets),
                f"{tag}: assets not pinned to Minh's 300dpi/dejavuserif setup",
            )

            prs = Presentation(str(out_pptx))
            check(len(prs.slides) == 4, f"{tag}: slide count={len(prs.slides)}")
            for slide_idx in (1, 2):  # slides 2 and 3 (0-based) carry formulas
                slide = prs.slides[slide_idx]
                xml = slide.shapes._spTree.xml
                has_pic = "<p:pic" in xml and "a:blip" in xml
                has_omml = "<m:oMath" in xml or "oMathPara" in xml
                if expect_omml and slide_idx == 2:
                    # Slide 3 has one explicit formula -> editable OMML + PNG fallback.
                    check(has_omml and has_pic, f"{tag} slide 3: expected OMML + PNG fallback")
                elif expect_omml:
                    # Slide 2 has two inline formulas -> multiline stacked PNG fallback (OMML is single-line only).
                    check(has_pic, f"{tag} slide 2: stacked multiline formula PNG fallback missing")
                else:
                    check(has_pic, f"{tag} slide {slide_idx + 1}: formula PNG picture missing from PPTX")
                visible = "\n".join(
                    sh.text_frame.text for sh in slide.shapes if getattr(sh, "has_text_frame", False)
                )
                check(
                    all(g not in visible for g in formula_glyphs),
                    f"{tag} slide {slide_idx + 1}: formula glyph leaked in text: {visible[:160]}",
                )

            out_html = td_path / "preview.html"
            prev = ha.build_preview(
                spec,
                out_html=out_html,
                out_notes=td_path / "notes.md",
                math_out_dir=td_path / "html_math",
            )
            html = out_html.read_text(encoding="utf-8")
            check(prev["status"] == "SAVED" and not prev["math_warnings"], f"{tag}: html warnings: {prev['math_warnings']}")
            embedded_count = html.count('class="math-img"') + html.count('class="formula-image"')
            check(embedded_count >= 3, f"{tag}: expected >=3 embedded formula images, got {embedded_count}")
            check(html.count('class="math-missing"') == 0, f"{tag}: math-missing block in HTML")
            visible_html = _re.sub(r'data:image/[^"\']+', "", html)
            check(
                all(g not in visible_html for g in formula_glyphs),
                f"{tag}: formula glyph leaked into visible HTML text",
            )

    # Multiline math_latex fallback in the academic HTML path routes through formula_mapper/Minh.
    multi = ha._academic_formula({"math_latex": "a = b\nc = d"}, "#14181F")
    check('class="formula-image"' in multi and 'data:image/png;base64,' in multi, f"multiline academic HTML fallback failed: {multi[:120]}")

    return passed, total, failures


def test_canva_integration() -> tuple[int, int, list[str]]:
    passed = 0
    total = 0
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            failures.append("canva: " + msg)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        math_dir = td_path / "math"
        spec = _sample_spec()

        # create-design payload maps formulas and carries math_assets.
        cr = cb.build_create_design_payload(copy.deepcopy(spec), final=True, math_out_dir=math_dir)
        check(not cr["errors"], f"create-design errors={cr['errors']}")
        check(len(cr["math_assets"]) >= 3 and cr["checks"]["math_asset_count"] == len(cr["math_assets"]), "create-design math_assets missing")
        payload_json = json.dumps(cr["payload"], ensure_ascii=False)
        check(r"\frac" not in payload_json and "\\sum" not in payload_json, "raw LaTeX leaked into create-design payload")
        sections = cr["payload"]["outline"]["sections"]
        check(any("Formula is rendered as a separate transparent PNG image" in (s.get("description") or "") for s in sections), "formula note missing from outline description")

        # autofill field mapping without asset IDs warns to upload via Canva tools.
        dataset_schema = {
            "fields": [
                {"name": "deck_title", "type": "text"},
                {"name": "slide_2_math", "type": "image"},
                {"name": "slide_4_equation", "type": "image"},
                {"name": "hero_image", "type": "image"},
            ]
        }
        af = cb.build_autofill_payload(
            copy.deepcopy(spec),
            dataset_schema,
            brand_template_id="BT_MATH",
            final=True,
            math_out_dir=math_dir,
        )
        check(not af["errors"], f"autofill errors={af['errors']}")
        check("slide_2_math" in af["unfilled_fields"] and "slide_4_equation" in af["unfilled_fields"], f"math fields should be unfilled without IDs: {af['unfilled_fields']}")
        check("hero_image" in af["unfilled_fields"], "hero_image should remain unfilled")
        check(any("create-upload-url" in w and "slide_2_math" in w for w in af["warnings"]), f"missing upload warning: {af['warnings']}")
        check(not any("hero_image" in w and "formula image" in w for w in af["warnings"]), "hero_image misclassified as formula field")

        # math_asset_map fills image fields.
        spec_map = copy.deepcopy(spec)
        spec_map["math_asset_map"] = {"slide_2_math": "AF_MATH_2", "slide_4_equation": {"asset_id": "AF_MATH_4"}}
        af2 = cb.build_autofill_payload(
            spec_map,
            dataset_schema,
            brand_template_id="BT_MATH",
            final=True,
            math_out_dir=math_dir,
        )
        check(not af2["errors"], f"mapped autofill errors={af2['errors']}")
        check("slide_2_math" in af2["filled_fields"] and "slide_4_equation" in af2["filled_fields"], f"mapped fields not filled: {af2['filled_fields']}")
        check((af2["payload"]["data"].get("slide_2_math") or {}).get("asset_id") == "AF_MATH_2", "wrong asset id for slide_2_math")
        check((af2["payload"]["data"].get("slide_4_equation") or {}).get("asset_id") == "AF_MATH_4", "wrong asset id for slide_4_equation")
        check((af2["payload"]["data"].get("deck_title") or {}).get("text") == "Báo cáo công thức", "deck_title not mapped")

        # slide-level math_asset_id also fills.
        spec_slide_aid = copy.deepcopy(spec)
        spec_slide_aid["slides"][1]["math_asset_id"] = "AF_SLIDE_2"
        spec_slide_aid["slides"][3]["math_asset_id"] = "AF_SLIDE_4"
        af3 = cb.build_autofill_payload(
            spec_slide_aid,
            dataset_schema,
            brand_template_id="BT_MATH",
            final=True,
            math_out_dir=math_dir,
        )
        check("slide_2_math" in af3["filled_fields"] and "slide_4_equation" in af3["filled_fields"], f"slide math_asset_id not used: {af3['filled_fields']}")
        check((af3["payload"]["data"].get("slide_2_math") or {}).get("asset_id") == "AF_SLIDE_2", "slide-level asset id wrong")

        # verifier: clean rendered math deck passes without SLIDE-MATH-02.
        mapped = fm.map_slide_spec_math(copy.deepcopy(spec), render=False, detect_inline=True)["spec"]
        read_pages = [
            {"page_id": f"p{i}", "elements": [{"text": cb._visible_slide_text(sl)}]}
            for i, sl in enumerate(mapped["slides"], start=1)
            if isinstance(sl, dict)
        ]
        read_clean = {"design_id": "D_MATH_CLEAN", "pages": read_pages}
        rep_clean = cb.verify_canva_design(copy.deepcopy(spec), read_clean)
        check(
            "SLIDE-MATH-02" not in rep_clean["findings_by_rule"]
            and rep_clean["status"] in {"PASS", "PASS_WITH_WARNINGS"},
            f"clean math read flagged: status={rep_clean['status']} rules={rep_clean['findings_by_rule']} findings={[f['message'] for f in rep_clean['findings']]}",
        )

        # verifier: typed Unicode formula text on page -> CRITICAL SLIDE-MATH-02 hard gate.
        read_typed = copy.deepcopy(read_clean)
        read_typed["pages"][1]["elements"].append({"text": "Quá tải: So mật độ ρt = Ct/A với ngưỡng."})
        rep_typed = cb.verify_canva_design(copy.deepcopy(spec), read_typed)
        math_findings = [f for f in rep_typed["findings"] if f["rule_id"] == "SLIDE-MATH-02"]
        check(
            rep_typed["status"] == "BLOCKED"
            and any(f["severity"] == "CRITICAL" and f["layer"] == "hard_gate" for f in math_findings),
            f"typed formula not blocked: status={rep_typed['status']} findings={math_findings}",
        )

        # verifier: raw LaTeX in Canva text -> CRITICAL SLIDE-MATH-02 hard gate.
        read_latex = copy.deepcopy(read_clean)
        read_latex["pages"][2]["elements"].append({"text": r"\frac{1}{N}\sum_{i=1}^N |C_i - \hat{C}_i|"})
        rep_latex = cb.verify_canva_design(copy.deepcopy(spec), read_latex)
        latex_findings = [f for f in rep_latex["findings"] if f["rule_id"] == "SLIDE-MATH-02"]
        check(
            rep_latex["status"] == "BLOCKED"
            and any(f["severity"] == "CRITICAL" and f["layer"] == "hard_gate" for f in latex_findings),
            f"raw LaTeX not blocked: status={rep_latex['status']} findings={latex_findings}",
        )

        # sequence planner includes Canva upload tools before autofill/create.
        sel = {
            "status": "SELECTED",
            "selected_source": "canva_brand_template",
            "selected_id": "BT_MATH",
            "recommended_action": "autofill-design",
            "canva_hints": {"search_queries": ["defense"]},
        }
        plan = cb.plan_canva_sequence(sel, has_canva_mcp=True, math_assets=cr["math_assets"])
        tools = [s["tool"] for s in plan["steps"]]
        check("create-upload-url" in tools, f"upload tool missing from plan: {tools}")
        if "create-upload-url" in tools and "autofill-design" in tools:
            check(tools.index("create-upload-url") < tools.index("autofill-design"), "upload step should precede autofill-design")
        check(any("formula PNG" in s["purpose"] for s in plan["steps"]), "plan lacks formula insertion step")
        local_plan = cb.plan_canva_sequence(sel, has_canva_mcp=False, math_assets=cr["math_assets"])
        check(
            local_plan["strategy"] == "local_fallback"
            and any("pptx_adapter" in s["tool"] for s in local_plan["steps"]),
            "local fallback plan broken",
        )

        # CLI smoke: build-payload + plan-canva-sequence.
        spec_p = td_path / "spec.json"
        sel_p = td_path / "sel.json"
        out_payload = td_path / "payload.json"
        out_plan = td_path / "plan.json"
        spec_p.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        sel_p.write_text(json.dumps(sel, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills" / "slide-slop" / "scripts" / "canva_bridge.py"),
                "build-payload",
                "--spec",
                str(spec_p),
                "--mode",
                "create-design",
                "--final",
                "--math-out-dir",
                str(td_path / "cli_math"),
                "--out",
                str(out_payload),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        ok_payload = proc.returncode == 0 and out_payload.exists()
        if ok_payload:
            try:
                pj = json.loads(out_payload.read_text(encoding="utf-8"))
                ok_payload = not pj.get("errors") and len(pj.get("math_assets") or []) >= 3
            except Exception:
                ok_payload = False
        check(ok_payload, f"build-payload CLI failed rc={proc.returncode} stderr={proc.stderr[:200]}")

        proc2 = subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills" / "slide-slop" / "scripts" / "canva_bridge.py"),
                "plan-canva-sequence",
                "--selection",
                str(sel_p),
                "--spec",
                str(spec_p),
                "--out",
                str(out_plan),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        ok_plan = proc2.returncode == 0 and out_plan.exists()
        if ok_plan:
            try:
                pj2 = json.loads(out_plan.read_text(encoding="utf-8"))
                ok_plan = any(s.get("tool") == "create-upload-url" for s in pj2.get("steps") or [])
            except Exception:
                ok_plan = False
        check(ok_plan, f"plan CLI failed rc={proc2.returncode} stderr={proc2.stderr[:200]}")

    return passed, total, failures


def run_all() -> tuple[int, int, list[str]]:
    total_passed = 0
    total_count = 0
    all_failures: list[str] = []
    for fn in (
        test_render_math_png,
        test_formula_mapper_api,
        test_pptx_html_integration,
        test_all_styles_formula_rendering,
        test_canva_integration,
    ):
        p, c, fails = fn()
        total_passed += p
        total_count += c
        all_failures.extend(fails)
    return total_passed, total_count, all_failures


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    passed, total, failures = run_all()
    for f in failures:
        print(f"[FAIL] {f}")
    print(f"[FORMULA_MAPPING] {passed}/{total} checks passed")
    if failures or passed < total:
        sys.exit(1)
    print("[PASS] All formula mapping evals passed.")


if __name__ == "__main__":
    main()
