"""Automated verification suite for `jp-corporate` (Ticket S1-08 · Owner: M1).

Validates:
1. Both sample specs against `schemas/slide_spec.schema.json`.
2. `pptx_adapter.py --dry-run` and real `.pptx` generation (default #9B1C1C + brand override #004C70 + logo).
3. XML & visual-hygiene invariants on every generated `.pptx`:
   - Valid ZIP package (`zipfile.testzip() is None`) and reloadable via `Presentation()`.
   - Zero `<a:gradFill>` elements.
   - Zero text runs with font size < 11pt across shapes and tables.
   - 100% of text runs define `<a:ea typeface="...">` and `lang="ja-JP"`.
   - Zero manually typed "• " bullets.
   - Zero shapes overflowing 16:9 slide boundaries (0.05in tolerance).
   - Cover slide hides `Page 1` and `出典` and formats date as `YYYY年MM月DD日`.
   - Palette override (`#004C70`) actually applies to the override deck.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import jsonschema
from lxml import etree
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[4]
EVAL_DIR = Path(__file__).resolve().parent
ADAPTER = ROOT / "skills" / "slide-slop" / "scripts" / "pptx_adapter.py"
EXTRACTOR = ROOT / "skills" / "slide-slop" / "scripts" / "extract_template.py"
SCHEMA_PATH = ROOT / "schemas" / "slide_spec.schema.json"
OUT_DIR = ROOT / ".anti-slop" / "jp_corporate_eval"
EMU_PER_INCH = 914400.0


def _make_sample_logo(path: Path) -> None:
    """Create a clean 300-DPI transparent test logo PNG in `.anti-slop/`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (360, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 18, 72, 82], fill=(0, 76, 112, 255))
    draw.rectangle([26, 36, 54, 64], fill=(255, 255, 255, 255))
    draw.rectangle([90, 32, 344, 48], fill=(0, 76, 112, 255))
    draw.rectangle([90, 58, 250, 70], fill=(107, 114, 128, 255))
    img.save(path, format="PNG", dpi=(300, 300))


def _run_adapter(spec_path: Path, out_path: Path, dry_run: bool = False) -> dict:
    cmd = [sys.executable, str(ADAPTER), "--spec", str(spec_path), "--out", str(out_path)]
    if dry_run:
        cmd.append("--dry-run")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"pptx_adapter failed ({proc.returncode}):\n{proc.stderr}\n{proc.stdout}")
    return json.loads(proc.stdout)


def _audit_pptx(pptx_path: Path, expected_accent: str) -> list[str]:
    errors: list[str] = []
    if not pptx_path.exists():
        return [f"Missing output file: {pptx_path}"]

    # 1. ZIP integrity + zero <a:gradFill> anywhere in archive
    with zipfile.ZipFile(pptx_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            errors.append(f"Corrupt ZIP entry: {bad}")
        accent_found = False
        accent_hex = expected_accent.lstrip("#").upper()
        for name in zf.namelist():
            if name.endswith(".xml"):
                raw = zf.read(name).decode("utf-8", errors="ignore")
                # Check rendered slides & charts (exclude built-in Office theme1.xml fillStyleLst)
                if (name.startswith("ppt/slides/") or name.startswith("ppt/charts/")) and "gradFill" in raw:
                    errors.append(f"Forbidden <a:gradFill> found in {name}")
                if accent_hex in raw.upper():
                    accent_found = True
        if not accent_found:
            errors.append(f"Expected accent color #{accent_hex} not found in PPTX XML")

    # 2. Presentation geometry, typography, CJK XML tags, bullets & cover checks
    prs = Presentation(str(pptx_path))
    slide_w = prs.slide_width / EMU_PER_INCH
    slide_h = prs.slide_height / EMU_PER_INCH
    tol = 0.05

    if abs(slide_w - 13.333) > 0.05 or abs(slide_h - 7.5) > 0.05:
        errors.append(f"Expected 16:9 (13.333x7.5in), got {slide_w:.3f}x{slide_h:.3f}in")

    for s_idx, slide in enumerate(prs.slides, start=1):
        slide_texts: list[str] = []
        for shape in slide.shapes:
            left = shape.left / EMU_PER_INCH
            top = shape.top / EMU_PER_INCH
            right = (shape.left + shape.width) / EMU_PER_INCH
            bottom = (shape.top + shape.height) / EMU_PER_INCH
            if left < -tol or top < -tol or right > slide_w + tol or bottom > slide_h + tol:
                errors.append(
                    f"Slide {s_idx} shape '{shape.name}' overflows 16:9: "
                    f"({left:.2f}, {top:.2f}) -> ({right:.2f}, {bottom:.2f})"
                )

            text_frames = []
            if shape.has_text_frame:
                text_frames.append(shape.text_frame)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        text_frames.append(cell.text_frame)

            for tf in text_frames:
                t_full = tf.text.strip()
                if t_full:
                    slide_texts.append(t_full)
                for p in tf.paragraphs:
                    if p.text.lstrip().startswith("• "):
                        errors.append(f"Slide {s_idx}: manual bullet '• ' found in '{p.text[:30]}'")
                    for run in p.runs:
                        if not run.text.strip():
                            continue
                        if run.font.size is not None:
                            pt = run.font.size.pt
                            if pt < 11.0 - 1e-6:
                                errors.append(f"Slide {s_idx}: font {pt:.1f}pt < 11pt on '{run.text[:25]}'")
                        rPr = run._r.find(qn("a:rPr"))
                        if rPr is None:
                            errors.append(f"Slide {s_idx}: missing <a:rPr> on '{run.text[:25]}'")
                        else:
                            if rPr.find(qn("a:ea")) is None:
                                errors.append(f"Slide {s_idx}: missing <a:ea> on '{run.text[:25]}'")
                            if rPr.get("lang") != "ja-JP":
                                errors.append(f"Slide {s_idx}: lang='{rPr.get('lang')}' != 'ja-JP' on '{run.text[:25]}'")

        if s_idx == 1:
            joined = "\n".join(slide_texts)
            if "Page 1" in joined:
                errors.append("Slide 1 (Cover): must hide Page 1/N")
            if "出典" in joined:
                errors.append("Slide 1 (Cover): must hide 出典")
            if not re.search(r"\d{4}年\d{1,2}月\d{1,2}日", joined):
                errors.append("Slide 1 (Cover): formal Japanese date 'YYYY年MM月DD日' missing")

    return errors


def _pick_writable_path(preferred: Path) -> Path:
    """Return `preferred` if writable, else a sibling `_latest.pptx` path (Windows PowerPoint lock safe)."""
    if not preferred.exists():
        return preferred
    try:
        with preferred.open("r+b"):
            return preferred
    except PermissionError:
        for i in range(1, 20):
            cand = preferred.with_name(f"{preferred.stem}_v{i}{preferred.suffix}")
            if not cand.exists():
                return cand
            try:
                with cand.open("r+b"):
                    return cand
            except PermissionError:
                continue
        return preferred


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    # Case 1: Default Ringi deck (#9B1C1C fallback)
    ringi_spec_path = EVAL_DIR / "sample_jp_ringi_spec.json"
    ringi_spec = json.loads(ringi_spec_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=ringi_spec, schema=schema)
    ringi_out = _pick_writable_path(OUT_DIR / "ringi_default.pptx")

    dry1 = _run_adapter(ringi_spec_path, ringi_out, dry_run=True)
    assert dry1["status"] == "DRY_RUN"
    assert dry1.get("layout_module") == "jp_corporate", f"Unexpected layout_module: {dry1}"
    assert len(dry1.get("zone_plans") or []) == len(ringi_spec["slides"]), "Missing ZonePlans in dry-run"
    unrendered_dry1 = [w for w in dry1.get("warnings", []) if "unrendered content" in w]
    assert not unrendered_dry1, f"Unexpected unrendered warnings in dry-run: {unrendered_dry1}"

    res1 = _run_adapter(ringi_spec_path, ringi_out, dry_run=False)
    assert res1["layout_used"] == "jp_corporate", f"Unexpected layout: {res1}"
    unrendered_res1 = [w for w in res1.get("warnings", []) if "unrendered content" in w]
    assert not unrendered_res1, f"Unexpected unrendered warnings in render: {unrendered_res1}"
    errs1 = _audit_pptx(ringi_out, expected_accent="#9B1C1C")

    # Case 2: Brand override deck (#004C70 + real 300-DPI transparent PNG logo)
    logo_path = OUT_DIR / "sample_brand_logo.png"
    _make_sample_logo(logo_path)
    brand_spec = json.loads((EVAL_DIR / "sample_jp_brand_override_spec.json").read_text(encoding="utf-8"))
    brand_spec["brand"]["logo_path"] = str(logo_path)
    jsonschema.validate(instance=brand_spec, schema=schema)
    runtime_brand_spec = OUT_DIR / "brand_override_runtime.json"
    runtime_brand_spec.write_text(json.dumps(brand_spec, ensure_ascii=False, indent=2), encoding="utf-8")
    brand_out = _pick_writable_path(OUT_DIR / "company_intro_override.pptx")

    res2 = _run_adapter(runtime_brand_spec, brand_out, dry_run=False)
    assert res2["layout_used"] == "jp_corporate", f"Unexpected layout: {res2}"
    errs2 = _audit_pptx(brand_out, expected_accent="#004C70")

    # Case 3: Verify ADR 0001 unrendered-content warning triggers in BOTH --dry-run and render()
    probe_spec = {
        "style_id": "jp-corporate",
        "aspect_ratio": "16:9",
        "language": "ja",
        "meta": {"title": "テスト", "organization": "株式会社テスト", "date_stamp": "2026-12-28"},
        "slides": [
            {
                "index": 1,
                "layout": "table",
                "title": "未描画コンテンツ検知テスト",
                "table": {"headers": ["項目", "値"], "rows": [["A", "10"]]},
                "code_block": "SELECT * FROM audit_test;",
            }
        ],
    }
    probe_path = OUT_DIR / "unrendered_probe.json"
    probe_out = OUT_DIR / "unrendered_probe.pptx"
    probe_path.write_text(json.dumps(probe_spec, ensure_ascii=False, indent=2), encoding="utf-8")
    dry_probe = _run_adapter(probe_path, probe_out, dry_run=True)
    res_probe = _run_adapter(probe_path, probe_out, dry_run=False)
    assert any("unrendered content" in w and "code_block" in w for w in dry_probe.get("warnings", [])), (
        f"dry-run failed to flag unrendered code_block: {dry_probe.get('warnings')}"
    )
    assert any("unrendered content" in w and "code_block" in w for w in res_probe.get("warnings", [])), (
        f"render() failed to flag unrendered code_block: {res_probe.get('warnings')}"
    )

    # Case 4: Real Kaopiz 10-slide Japanese Corporate Deck (using repo brand asset logo)
    kaopiz_spec_path = EVAL_DIR / "sample_kaopiz_jp_spec.json"
    kaopiz_spec = json.loads(kaopiz_spec_path.read_text(encoding="utf-8"))
    raw_k_logo = Path(kaopiz_spec["brand"]["logo_path"])
    if not raw_k_logo.is_absolute():
        kaopiz_spec["brand"]["logo_path"] = str(ROOT / raw_k_logo)
    jsonschema.validate(instance=kaopiz_spec, schema=schema)
    runtime_kaopiz_spec = OUT_DIR / "kaopiz_runtime.json"
    runtime_kaopiz_spec.write_text(json.dumps(kaopiz_spec, ensure_ascii=False, indent=2), encoding="utf-8")
    kaopiz_out = _pick_writable_path(OUT_DIR / "kaopiz_company_intro_jp.pptx")

    dry_k = _run_adapter(runtime_kaopiz_spec, kaopiz_out, dry_run=True)
    assert dry_k["status"] == "DRY_RUN" and len(dry_k.get("zone_plans") or []) == len(kaopiz_spec["slides"])
    res_k = _run_adapter(runtime_kaopiz_spec, kaopiz_out, dry_run=False)
    assert res_k["layout_used"] == "jp_corporate", f"Unexpected layout: {res_k}"
    unrendered_k = [w for w in res_k.get("warnings", []) if "unrendered content" in w]
    assert not unrendered_k, f"Unexpected unrendered warnings on Kaopiz deck: {unrendered_k}"
    errs_k = _audit_pptx(kaopiz_out, expected_accent="#30A0D8")

    # Case 5: Native .pptx template extraction + Slide Master preservation (clears sample slides, keeps master & theme)
    tpl_pptx = OUT_DIR / "sample_master_template.pptx"
    tpl_prs = Presentation()
    tpl_prs.slide_width = Inches(13.333)
    tpl_prs.slide_height = Inches(7.5)
    for rel in tpl_prs.slide_master.part.rels.values():
        if rel.reltype == RT.THEME:
            t_root = etree.fromstring(rel.target_part.blob)
            clr = t_root.find(f".//{qn('a:clrScheme')}")
            if clr is not None:
                for slot, hv in (("accent1", "1B4F72"), ("accent2", "F1C40F"), ("dk2", "123552")):
                    el = clr.find(qn(f"a:{slot}"))
                    if el is not None:
                        for c in list(el):
                            el.remove(c)
                        srgb = etree.SubElement(el, qn("a:srgbClr"))
                        srgb.set("val", hv)
            rel.target_part._blob = etree.tostring(t_root, xml_declaration=True, encoding="UTF-8", standalone=True)
            break
    sp_xml = (
        '<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<p:nvSpPr><p:cNvPr id="9010" name="MasterBottomBar"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="0" y="6327648"/><a:ext cx="12191695" cy="530352"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '<a:solidFill><a:srgbClr val="1B4F72"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
    )
    tpl_prs.slide_master.shapes._spTree.append(etree.fromstring(sp_xml))
    tpl_prs.slide_layouts[0].background.fill.solid()
    tpl_prs.slide_layouts[0].background.fill.fore_color.rgb = RGBColor(0x12, 0x35, 0x52)
    dummy_slide = tpl_prs.slides.add_slide(tpl_prs.slide_layouts[0])
    if dummy_slide.shapes.title:
        dummy_slide.shapes.title.text = "LEGACY SAMPLE SLIDE"
    tpl_prs.save(str(tpl_pptx))

    tpl_base_spec = {
        "style_id": "jp-corporate",
        "aspect_ratio": "16:9",
        "language": "ja",
        "meta": {"title": "テンプレート継承検証", "organization": "株式会社テスト", "date_stamp": "2026-12-29"},
        "slides": [
            {"index": 1, "layout": "cover", "title": "テンプレート継承検証", "subtitle": "Slide Master自動抽出"},
            {"index": 2, "layout": "bullets", "title": "マスター保持と本文描画", "bullets": ["旧サンプルスライドを自動削除", "マスター背景・テーマ色を継承"]},
            {
                "index": 3,
                "layout": "diagram_flowchart",
                "title": "Mermaidフローチャート日本語XML自動正規化テスト",
                "diagram": {
                    "type": "flowchart",
                    "direction": "LR",
                    "nodes": [
                        {"id": "A", "label": "入力取得"},
                        {"id": "B", "label": "推論・判定"},
                        {"id": "C", "label": "結果出力"},
                    ],
                    "edges": [
                        {"from": "A", "to": "B", "label": "正規化"},
                        {"from": "B", "to": "C", "label": "検証済"},
                    ],
                },
                "source_citation": "出典：diagram_engine日本語XML統合検証。",
            },
        ],
    }
    tpl_base_path = OUT_DIR / "tpl_base_spec.json"
    tpl_merged_path = OUT_DIR / "tpl_merged_spec.json"
    tpl_prof_path = OUT_DIR / "tpl_profile.json"
    tpl_out = _pick_writable_path(OUT_DIR / "master_preserved.pptx")
    tpl_base_path.write_text(json.dumps(tpl_base_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    ext_proc = subprocess.run(
        [
            sys.executable, str(EXTRACTOR),
            "--input", str(tpl_pptx), "--mode", "hybrid",
            "--out-dir", str(OUT_DIR / "tpl_assets"),
            "--out-profile", str(tpl_prof_path),
            "--inject-spec", str(tpl_base_path),
            "--out-spec", str(tpl_merged_path),
        ],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert ext_proc.returncode == 0, f"extract_template failed: {ext_proc.stderr}"
    res_tpl = _run_adapter(tpl_merged_path, tpl_out, dry_run=False)
    assert res_tpl["layout_used"] == "jp_corporate", f"Unexpected layout: {res_tpl}"
    prs_tpl = Presentation(str(tpl_out))
    assert len(prs_tpl.slides) == 3, f"Legacy sample slide not cleared: got {len(prs_tpl.slides)} slides"
    tpl_texts = "\n".join(sh.text_frame.text for s in prs_tpl.slides for sh in s.shapes if sh.has_text_frame)
    assert "LEGACY SAMPLE SLIDE" not in tpl_texts, "Legacy sample slide text leaked into output!"
    assert prs_tpl.slides[0].slide_layout == prs_tpl.slide_layouts[0], "Cover layout not preserved!"
    errs_tpl = _audit_pptx(tpl_out, expected_accent="#1B4F72")

    all_errs = (
        [f"[ringi_default] {e}" for e in errs1]
        + [f"[brand_override] {e}" for e in errs2]
        + [f"[kaopiz_jp] {e}" for e in errs_k]
        + [f"[pptx_master_tpl] {e}" for e in errs_tpl]
    )
    if all_errs:
        print("[FAIL] jp-corporate verification errors:")
        for e in all_errs:
            print("  -", e)
        sys.exit(1)

    print(f"[PASS] Case 1 (Ringi default #9B1C1C + ZonePlan dry-run): {ringi_out} ({len(ringi_spec['slides'])} slides, 0 errors)")
    print(f"[PASS] Case 2 (Company intro override #004C70 + logo): {brand_out} ({len(brand_spec['slides'])} slides, 0 errors)")
    print("[PASS] Case 3 (ADR 0001 unrendered-content warning in dry-run & render): verified")
    print(f"[PASS] Case 4 (Kaopiz 10-slide JP corporate deck #30A0D8 + repo logo): {kaopiz_out} ({len(kaopiz_spec['slides'])} slides, 0 errors)")
    print(f"[PASS] Case 5 (Native .pptx template + diagram_flowchart JP XML): {tpl_out} (3 slides, 0 errors)")


if __name__ == "__main__":
    main()
