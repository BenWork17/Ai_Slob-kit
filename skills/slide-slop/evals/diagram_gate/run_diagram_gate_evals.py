"""End-to-end eval harness for diagram gate, mid-process clarification, and anti-fabrication rules.

Tests:
1. Complexity scoring + suitability + visual selection across all diagram types
2. Grounded diagram_draft extraction + evidence cross-check (VERIFIED / UNVERIFIED / CONFLICT)
3. Clarification protocol (blocking & non-blocking, tie break, missing data, brand surface_mode)
4. Anti-fabrication audit (SLIDE-FACT-01/10/11/14/15/16, SLIDE-DIAG-01/02)
5. Rendered PPTX geometry/anti-slop checks (0 overflow, 0 gradFill, labels+unit+citation, notes)
6. Rendered HTML preview checks (offline, 0 gradient, diagram markup)
7. Corporate western-keynote diagram rendering

Run:
    python skills/slide-slop/evals/diagram_gate/run_diagram_gate_evals.py
"""

from __future__ import annotations

import copy
import json
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[4]
HTML_DIR = ROOT / "skills" / "slide-slop" / "html"
SCRIPTS_DIR = ROOT / "skills" / "slide-slop" / "scripts"
LAYOUTS_DIR = ROOT / "skills" / "slide-slop" / "layouts"
for _p in (str(ROOT), str(HTML_DIR), str(SCRIPTS_DIR), str(LAYOUTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import diagram_planner as dp  # noqa: E402
import mermaid_adapter as ma  # noqa: E402
import check_anti_fabrication as caf  # noqa: E402
import pptx_adapter as pa  # noqa: E402
import html_adapter as ha  # noqa: E402
from core.score_engine import compute_score  # noqa: E402

OUT_DIR = ROOT / ".anti-slop" / "diagram_gate_eval"
FIX_DIR = OUT_DIR / "fixtures"
RENDER_DIR = OUT_DIR / "rendered"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _base_spec(style_id: str = "standard-clean", extra_brand: dict[str, Any] | None = None) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "style_id": style_id,
        "aspect_ratio": "16:9",
        "language": "vi",
        "meta": {
            "title": "Diagram Gate Eval",
            "subtitle": "",
            "presenter": "PVTA Eval",
            "organization": "Kaopiz",
            "date_stamp": "2026-12-28",
        },
        "slides": [
            {"index": 1, "layout": "bullets", "title": "Tổng quan đánh giá", "bullets": ["Nội dung kiểm chứng"]},
        ],
    }
    if extra_brand:
        spec["brand"] = extra_brand
    return spec


class _RenderedMarkup(HTMLParser):
    """Collect classes from HTML elements, not from the shared stylesheet."""

    def __init__(self) -> None:
        super().__init__()
        self.classes: set[str] = set()
        self.has_svg = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.has_svg |= tag == "svg"
        for key, value in attrs:
            if key == "class" and value:
                self.classes.update(value.split())


def _inspect_rendered(pptx_path: Path, html_path: Path | None = None) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    w_emu, h_emu = int(prs.slide_width), int(prs.slide_height)
    overflow = 0
    all_texts: list[str] = []
    notes_count = 0
    for slide in prs.slides:
        stexts = []
        for shape in slide.shapes:
            left, top, width, height = int(shape.left), int(shape.top), int(shape.width), int(shape.height)
            if (left < -12700 or top < -12700 or left + width > w_emu + 12700 or top + height > h_emu + 12700):
                overflow += 1
            if shape.has_text_frame and shape.text_frame.text.strip():
                stexts.append(shape.text_frame.text.strip())
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            stexts.append(cell.text.strip())
        joined = "\n".join(stexts)
        all_texts.append(joined)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
            notes_count += 1
    grad_count = 0
    glue_count = 0
    purple_hex_count = 0
    slide_xml_all = ""
    with zipfile.ZipFile(pptx_path, "r") as zf:
        for name in zf.namelist():
            if name.startswith("ppt/slides/slide") and name.endswith(".xml"):
                xml = zf.read(name).decode("utf-8", errors="ignore")
                grad_count += xml.count("<a:gradFill")
                glue_count += xml.count("stCxn")
                purple_hex_count += sum(xml.upper().count(h) for h in ("8B5CF6", "7C3AED", "A855F7", "6D28D9", "9333EA"))
                slide_xml_all += xml
    html_info = None
    if html_path and html_path.exists():
        htext = html_path.read_text(encoding="utf-8")
        markup = _RenderedMarkup()
        markup.feed(htext)
        diagram_classes = {
            "hbar-wrap", "native-chart-wrap", "chart-horizontal", "timeline-strip", "pipeline-strip",
            "funnel-stack", "matrix-grid", "flywheel-ring", "pillars-strip", "flowchart-svg",
        }
        html_info = {
            "external_refs": len(re.findall(r'(?:src|href)\s*=\s*["\']https?://', htext, re.IGNORECASE)),
            "gradients": len(re.findall(r"(linear-gradient|radial-gradient)\s*\(", htext, re.IGNORECASE)),
            "has_diagram_markup": bool(diagram_classes & markup.classes),
            "has_svg": markup.has_svg,
        }
    return {
        "overflow": overflow,
        "grad_fill": grad_count,
        "glue_count": glue_count,
        "purple_hex_count": purple_hex_count,
        "slides": len(prs.slides),
        "notes_present": notes_count,
        "texts": all_texts,
        "html": html_info,
    }


def _render_and_audit(
    name: str,
    plan: dict[str, Any],
    source_path: Path,
    evidence_path: Path | None,
    style_id: str = "standard-clean",
    extra_brand: dict[str, Any] | None = None,
) -> dict[str, Any]:
    spec = _base_spec(style_id=style_id, extra_brand=extra_brand)
    spec = dp.inject_slide_into_spec(spec, plan)
    spec_path = RENDER_DIR / f"{name}_spec.json"
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    pptx_path = RENDER_DIR / f"{name}.pptx"
    build_res = pa.build_pptx(spec, out_path=str(pptx_path))
    html_path = RENDER_DIR / f"{name}.html"
    notes_path = RENDER_DIR / f"{name}_notes.md"
    html_res = ha.build_preview(spec, out_html=html_path, out_notes=notes_path)

    plan_path = RENDER_DIR / f"{name}_diagram_plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    audit = caf.run_audit(
        spec_path=spec_path,
        source_path=source_path,
        evidence_path=evidence_path,
        plan_path=plan_path,
        pptx_path=pptx_path,
    )
    insp = _inspect_rendered(pptx_path, html_path)
    return {
        "spec": spec,
        "spec_path": str(spec_path),
        "pptx_path": str(pptx_path),
        "html_path": str(html_path),
        "build": build_res,
        "html": html_res,
        "audit": audit,
        "inspection": insp,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIX_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []

    def record(case_id: str, passed: bool, detail: str) -> None:
        results.append({"id": case_id, "passed": bool(passed), "detail": detail})
        print(f"[{'PASS' if passed else 'FAIL'}] {case_id}: {detail}")

    # ------------------------------------------------------------------
    # Fixtures
    # ------------------------------------------------------------------
    bar_src = _write(FIX_DIR / "bar_input.md", """# Doanh thu nền tảng theo dịch vụ

| Dịch vụ | Doanh thu (tỷ VND) |
| --- | --- |
| Nền tảng AI | 120 tỷ VND |
| Cloud Ops | 95 tỷ VND |
| Product Studio | 68 tỷ VND |
| Security Suite | 54 tỷ VND |
""")
    ev_dir = FIX_DIR / "bar_evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    _write(ev_dir / "doanh_thu.csv", """Dịch vụ,Doanh thu (tỷ VND)
Nền tảng AI,120
Cloud Ops,95
Product Studio,68
Security Suite,54
""")
    ev_conflict = FIX_DIR / "bar_evidence_conflict"
    ev_conflict.mkdir(parents=True, exist_ok=True)
    _write(ev_conflict / "doanh_thu.csv", """Dịch vụ,Doanh thu (tỷ VND)
Nền tảng AI,120
Cloud Ops,99
Product Studio,68
Security Suite,54
""")

    timeline_src = _write(FIX_DIR / "timeline_input.md", """# Lộ trình phát triển nền tảng 2022–2025

- 2022: Thành lập trung tâm R&D tại Hà Nội
- 2023: Ra mắt nền tảng NDR v1.0
- 2024: Mở rộng sang thị trường Nhật Bản
- 2025: Đạt chứng nhận ISO 27001
""")

    pipeline_src = _write(FIX_DIR / "pipeline_input.md", """# Quy trình triển khai 4 bước

1. Thu thập yêu cầu: Khảo sát hệ thống hiện trạng của khách hàng
2. Thiết kế kiến trúc: Chốt sơ đồ thành phần và luồng dữ liệu
3. Triển khai và kiểm thử: Dựng môi trường staging và chạy kiểm thử hồi quy
4. Vận hành và bàn giao: Giám sát 30 ngày và tập huấn đội ngũ
""")

    funnel_src = _write(FIX_DIR / "funnel_input.md", """# Phễu chuyển đổi khách hàng doanh nghiệp

- TAM: Toàn bộ thị trường CNTT khu vực — 12000 khách hàng
- SAM: Doanh nghiệp tầm trung có nhu cầu chuyển đổi số — 3200 khách hàng
- SOM: Khách hàng mục tiêu năm hiện tại — 450 khách hàng
""")

    matrix_src = _write(FIX_DIR / "matrix_input.md", """# Ma trận định vị giải pháp 2x2

Trục X: Độ phức tạp triển khai (Thấp -> Cao)
Trục Y: Giá trị doanh nghiệp (Thấp -> Cao)
- Góc trên phải (Cao, Cao): Nền tảng AI, Cloud Ops
- Góc trên trái (Thấp, Cao): Product Studio
- Góc dưới trái (Thấp, Thấp): Security Suite
""")

    flywheel_src = _write(FIX_DIR / "flywheel_input.md", """# Vòng lặp tăng trưởng Flywheel nền tảng

Trung tâm: Nền tảng NDR

Vòng lặp gồm 4 nút:
1. Thu hút khách hàng mới
2. Triển khai nhanh gấp 2 lần
3. Tăng tỷ lệ giữ chân khách hàng
4. Khách hàng giới thiệu thêm đối tác mới
Sau đó quay lại bước 1.
""")

    low_src = _write(FIX_DIR / "low_complexity.md", """# Tăng trưởng ấn tượng

Chúng tôi đạt 68% tỷ lệ giữ chân khách hàng trong năm nay.
""")

    no_data_src = _write(FIX_DIR / "no_data_brief.md", """# Tuyên bố tầm nhìn

Chúng tôi xây dựng nền tảng an toàn, nhanh và dễ dùng cho mọi đội ngũ kỹ thuật.
""")

    tie_src = _write(FIX_DIR / "tie_input.md", """# Lộ trình triển khai 2022–2025

1. 2022: Nghiên cứu thị trường và kiến trúc hệ thống
2. 2023: Xây dựng nền tảng lõi
3. 2024: Thí điểm tại 3 khách hàng
4. 2025: Thương mại hóa toàn quốc
""")

    percent_src = _write(FIX_DIR / "percent_source.md", "Chúng tôi phục vụ 12 khách hàng doanh nghiệp tại Hà Nội trong năm nay.")

    # ------------------------------------------------------------------
    # EVAL-01: Horizontal bar with VERIFIED evidence
    # ------------------------------------------------------------------
    plan_bar = dp.plan_diagram(
        raw_text=bar_src.read_text(encoding="utf-8"),
        evidence_path=ev_dir,
        source_file_name=bar_src.name,
    )
    res_bar = _render_and_audit("eval01_bar_verified", plan_bar, bar_src, ev_dir)
    ok_bar = (
        plan_bar["complexity"]["is_high_complexity"]
        and plan_bar["suitable_for_diagram"] is True
        and plan_bar["recommended_visual"] == "horizontal_bar"
        and plan_bar["evidence_status"] == "VERIFIED"
        and not plan_bar["blocking"]
        and plan_bar["diagram_draft"]["chart"]["unit"] == "tỷ VND"
        and res_bar["audit"]["status"] in {"PASS", "PASS_WITH_WARNINGS"}
        and res_bar["audit"]["hard_gate_count"] == 0
        and res_bar["inspection"]["overflow"] == 0
        and res_bar["inspection"]["grad_fill"] == 0
        and res_bar["inspection"]["html"]["external_refs"] == 0
        and res_bar["inspection"]["html"]["gradients"] == 0
        and res_bar["inspection"]["html"]["has_diagram_markup"]
        and "120" in "\n".join(res_bar["inspection"]["texts"])
        and "tỷ VND" in "\n".join(res_bar["inspection"]["texts"])
    )
    record("EVAL-01_BAR_VERIFIED", ok_bar,
           f"visual={plan_bar['recommended_visual']} state={plan_bar['evidence_status']} audit={res_bar['audit']['status']} overflow={res_bar['inspection']['overflow']} grad={res_bar['inspection']['grad_fill']}")

    # ------------------------------------------------------------------
    # EVAL-02: Timeline
    # ------------------------------------------------------------------
    plan_tl = dp.plan_diagram(
        raw_text=timeline_src.read_text(encoding="utf-8"),
        source_file_name=timeline_src.name,
    )
    res_tl = _render_and_audit("eval02_timeline", plan_tl, timeline_src, None)
    ok_tl = (
        plan_tl["suitable_for_diagram"] is True
        and plan_tl["recommended_visual"] == "timeline"
        and len(plan_tl["diagram_draft"]["milestones"]) == 4
        and res_tl["audit"]["hard_gate_count"] == 0
        and res_tl["inspection"]["overflow"] == 0
        and res_tl["inspection"]["grad_fill"] == 0
    )
    record("EVAL-02_TIMELINE", ok_tl,
           f"visual={plan_tl['recommended_visual']} milestones={len(plan_tl.get('diagram_draft', {}).get('milestones', []))} audit={res_tl['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-03: Pipeline
    # ------------------------------------------------------------------
    plan_pl = dp.plan_diagram(
        raw_text=pipeline_src.read_text(encoding="utf-8"),
        source_file_name=pipeline_src.name,
    )
    res_pl = _render_and_audit("eval03_pipeline", plan_pl, pipeline_src, None)
    ok_pl = (
        plan_pl["suitable_for_diagram"] is True
        and plan_pl["recommended_visual"] == "pipeline"
        and len(plan_pl["diagram_draft"]["stages"]) == 4
        and res_pl["audit"]["hard_gate_count"] == 0
        and res_pl["inspection"]["overflow"] == 0
    )
    record("EVAL-03_PIPELINE", ok_pl,
           f"visual={plan_pl['recommended_visual']} stages={len(plan_pl.get('diagram_draft', {}).get('stages', []))} audit={res_pl['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-04: Funnel
    # ------------------------------------------------------------------
    plan_fn = dp.plan_diagram(
        raw_text=funnel_src.read_text(encoding="utf-8"),
        source_file_name=funnel_src.name,
    )
    res_fn = _render_and_audit("eval04_funnel", plan_fn, funnel_src, None)
    ok_fn = (
        plan_fn["suitable_for_diagram"] is True
        and plan_fn["recommended_visual"] == "funnel"
        and len(plan_fn["diagram_draft"]["funnel"]) == 3
        and res_fn["audit"]["hard_gate_count"] == 0
        and res_fn["inspection"]["overflow"] == 0
    )
    record("EVAL-04_FUNNEL", ok_fn,
           f"visual={plan_fn['recommended_visual']} tiers={len(plan_fn.get('diagram_draft', {}).get('funnel', []))} audit={res_fn['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-05: Matrix 2x2
    # ------------------------------------------------------------------
    plan_mx = dp.plan_diagram(
        raw_text=matrix_src.read_text(encoding="utf-8"),
        source_file_name=matrix_src.name,
    )
    res_mx = _render_and_audit("eval05_matrix", plan_mx, matrix_src, None)
    ok_mx = (
        plan_mx["suitable_for_diagram"] is True
        and plan_mx["recommended_visual"] == "matrix_2x2"
        and plan_mx["diagram_draft"]["x_low"] == "Thấp"
        and plan_mx["diagram_draft"]["x_high"] == "Cao"
        and res_mx["audit"]["hard_gate_count"] == 0
        and res_mx["inspection"]["overflow"] == 0
    )
    record("EVAL-05_MATRIX", ok_mx,
           f"visual={plan_mx['recommended_visual']} x=({plan_mx.get('diagram_draft', {}).get('x_low')}->{plan_mx.get('diagram_draft', {}).get('x_high')}) audit={res_mx['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-06: Flywheel
    # ------------------------------------------------------------------
    plan_fw = dp.plan_diagram(
        raw_text=flywheel_src.read_text(encoding="utf-8"),
        source_file_name=flywheel_src.name,
    )
    res_fw = _render_and_audit("eval06_flywheel", plan_fw, flywheel_src, None)
    ok_fw = (
        plan_fw["suitable_for_diagram"] is True
        and plan_fw["recommended_visual"] == "flywheel"
        and len(plan_fw["diagram_draft"]["flywheel_nodes"]) == 4
        and plan_fw["diagram_draft"]["flywheel_center"] == "Nền tảng NDR"
        and res_fw["audit"]["hard_gate_count"] == 0
        and res_fw["inspection"]["overflow"] == 0
    )
    record("EVAL-06_FLYWHEEL", ok_fw,
           f"visual={plan_fw['recommended_visual']} nodes={len(plan_fw.get('diagram_draft', {}).get('flywheel_nodes', []))} center={plan_fw.get('diagram_draft', {}).get('flywheel_center')} audit={res_fw['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-07: Low complexity -> no diagram
    # ------------------------------------------------------------------
    plan_low = dp.plan_diagram(raw_text=low_src.read_text(encoding="utf-8"), source_file_name=low_src.name)
    ok_low = (
        plan_low["complexity"]["is_high_complexity"] is False
        and plan_low["suitable_for_diagram"] is False
        and plan_low["recommended_visual"] in {"hero_metric", "statement"}
        and plan_low["diagram_draft"] is None
    )
    record("EVAL-07_LOW_COMPLEXITY", ok_low,
           f"score={plan_low['complexity']['score']} suitable={plan_low['suitable_for_diagram']} recommended={plan_low['recommended_visual']}")

    # ------------------------------------------------------------------
    # EVAL-08: Requested numeric chart without numeric data -> blocking clarification
    # ------------------------------------------------------------------
    plan_nodata = dp.plan_diagram(
        raw_text=no_data_src.read_text(encoding="utf-8"),
        want_chart=True,
        requested_visual="bar",
        source_file_name=no_data_src.name,
    )
    q_fields_nodata = [q["field"] for q in plan_nodata["clarifications"] if q.get("blocking")]
    ok_nodata = (
        plan_nodata["suitable_for_diagram"] is False
        and plan_nodata["blocking"] is True
        and "evidence_metric" in q_fields_nodata
        and plan_nodata["diagram_draft"] is None
    )
    record("EVAL-08_REQUEST_CHART_NO_DATA", ok_nodata,
           f"blocking={plan_nodata['blocking']} fields={q_fields_nodata} recommended={plan_nodata['recommended_visual']}")

    # ------------------------------------------------------------------
    # EVAL-09: Input vs evidence conflict -> STOP & ASK
    # ------------------------------------------------------------------
    plan_conf = dp.plan_diagram(
        raw_text=bar_src.read_text(encoding="utf-8"),
        evidence_path=ev_conflict,
        source_file_name=bar_src.name,
    )
    q_fields_conf = [q["field"] for q in plan_conf["clarifications"] if q.get("blocking")]
    ok_conf = (
        plan_conf["suitable_for_diagram"] is False
        and plan_conf["blocking"] is True
        and plan_conf["evidence_status"] == "CONFLICT"
        and len(plan_conf["anti_fabrication"]["conflicts"]) >= 1
        and "NO_SILENT_CONFLICT_RESOLUTION" in plan_conf["anti_fabrication"]["hard_rule_violations"]
        and "evidence_metric" in q_fields_conf
    )
    record("EVAL-09_CONFLICT_STOP_ASK", ok_conf,
           f"conflicts={len(plan_conf['anti_fabrication']['conflicts'])} blocking={plan_conf['blocking']} fields={q_fields_conf}")

    # ------------------------------------------------------------------
    # EVAL-10: Unsupported percentage mutation -> SLIDE-FACT-16 hard gate
    # ------------------------------------------------------------------
    spec_pct = _base_spec()
    spec_pct["slides"].append({
        "index": 2, "layout": "diagram_table", "title": "Tỷ lệ khách hàng",
        "table": {"headers": ["Chỉ số", "Giá trị"], "rows": [["Khách hàng doanh nghiệp", "12% khách hàng"]]},
        "source_citation": "Nguồn: User-provided input (UNVERIFIED)", "evidence_state": "UNVERIFIED",
    })
    spec_pct_path = _write(FIX_DIR / "spec_pct.json", json.dumps(spec_pct, ensure_ascii=False, indent=2))
    audit_pct = caf.run_audit(spec_path=spec_pct_path, source_path=percent_src)
    ok_pct = (
        audit_pct["status"] == "BLOCKED"
        and "SLIDE-FACT-16" in audit_pct["findings_by_rule"]
        and audit_pct["score"]["final_score"] <= 59
        and audit_pct["score"]["verdict"] == "BLOCKED"
    )
    record("EVAL-10_PERCENT_FABRICATION_BLOCKED", ok_pct,
           f"status={audit_pct['status']} rules={audit_pct['findings_by_rule']} score={audit_pct['score']['final_score']} {audit_pct['score']['verdict']}")

    # ------------------------------------------------------------------
    # EVAL-11: Fabricated timeline year/node mutation -> SLIDE-FACT-15 hard gate
    # ------------------------------------------------------------------
    spec_mut_tl = dp.inject_slide_into_spec(_base_spec(), plan_tl)
    spec_mut_tl["slides"][-1]["milestones"].append({"year": "2027", "name": "Thâm nhập thị trường châu Âu", "detail": ""})
    spec_mut_tl_path = _write(FIX_DIR / "spec_mut_timeline.json", json.dumps(spec_mut_tl, ensure_ascii=False, indent=2))
    audit_mut_tl = caf.run_audit(spec_path=spec_mut_tl_path, source_path=timeline_src)
    ok_mut_tl = (
        audit_mut_tl["status"] == "BLOCKED"
        and "SLIDE-FACT-15" in audit_mut_tl["findings_by_rule"]
        and audit_mut_tl["score"]["verdict"] == "BLOCKED"
    )
    record("EVAL-11_TIMELINE_FABRICATION_BLOCKED", ok_mut_tl,
           f"status={audit_mut_tl['status']} rules={audit_mut_tl['findings_by_rule']} score={audit_mut_tl['score']['final_score']}")

    # ------------------------------------------------------------------
    # EVAL-12: Missing evidence_dir -> UNVERIFIED allowed; promoting to VERIFIED -> SLIDE-FACT-14
    # ------------------------------------------------------------------
    plan_unv = dp.plan_diagram(raw_text=bar_src.read_text(encoding="utf-8"), source_file_name=bar_src.name)
    nonblock_qs = [q for q in plan_unv["clarifications"] if not q.get("blocking")]
    res_unv = _render_and_audit("eval12_unverified", plan_unv, bar_src, None)
    spec_promoted = copy.deepcopy(res_unv["spec"])
    spec_promoted["slides"][-1]["evidence_state"] = "VERIFIED"
    spec_promoted_path = _write(FIX_DIR / "spec_promoted.json", json.dumps(spec_promoted, ensure_ascii=False, indent=2))
    audit_promoted = caf.run_audit(spec_path=spec_promoted_path, source_path=bar_src)
    ok_unv = (
        plan_unv["suitable_for_diagram"] is True
        and plan_unv["evidence_status"] == "UNVERIFIED"
        and plan_unv["blocking"] is False
        and len(nonblock_qs) >= 1
        and "UNVERIFIED" in plan_unv["diagram_draft"]["source_citation"].upper()
        and res_unv["audit"]["hard_gate_count"] == 0
        and audit_promoted["status"] == "BLOCKED"
        and "SLIDE-FACT-14" in audit_promoted["findings_by_rule"]
    )
    record("EVAL-12_UNVERIFIED_AND_PROMOTION_GUARD", ok_unv,
           f"state={plan_unv['evidence_status']} nonblock={len(nonblock_qs)} clean_audit={res_unv['audit']['status']} promoted_blocked={audit_promoted['status']} rules={audit_promoted['findings_by_rule']}")

    # ------------------------------------------------------------------
    # EVAL-13: Ambiguous tie -> clarification chart_type
    # ------------------------------------------------------------------
    plan_tie = dp.plan_diagram(raw_text=tie_src.read_text(encoding="utf-8"), source_file_name=tie_src.name)
    q_fields_tie = [q["field"] for q in plan_tie["clarifications"] if q.get("blocking")]
    top2 = [c["visual"] for c in plan_tie["visual_candidates"][:2]]
    ok_tie = (
        plan_tie["blocking"] is True
        and plan_tie["suitable_for_diagram"] is False
        and "chart_type" in q_fields_tie
        and set(top2) >= {"timeline", "pipeline"}
    )
    record("EVAL-13_AMBIGUOUS_TIE_CLARIFY", ok_tie,
           f"candidates={[(c['visual'], c['score']) for c in plan_tie['visual_candidates'][:3]]} fields={q_fields_tie}")

    # ------------------------------------------------------------------
    # EVAL-14: New brand without surface_mode -> blocking surface_mode clarification
    # ------------------------------------------------------------------
    plan_brand = dp.plan_diagram(
        raw_text=bar_src.read_text(encoding="utf-8"),
        evidence_path=ev_dir,
        brand_mode=True,
        source_file_name=bar_src.name,
    )
    q_fields_brand = [q["field"] for q in plan_brand["clarifications"] if q.get("blocking")]
    ok_brand = (
        plan_brand["blocking"] is True
        and plan_brand["suitable_for_diagram"] is False
        and "surface_mode" in q_fields_brand
    )
    record("EVAL-14_BRAND_SURFACE_MODE_CLARIFY", ok_brand,
           f"blocking={plan_brand['blocking']} fields={q_fields_brand}")

    # ------------------------------------------------------------------
    # EVAL-15: Checklist keys on diagram_plan.json
    # ------------------------------------------------------------------
    required_keys = ["complexity", "suitable_for_diagram", "recommended_visual", "reason", "diagram_draft", "clarifications"]
    ok_keys = all(k in plan_bar for k in required_keys)
    record("EVAL-15_OUTPUT_CONTRACT_KEYS", ok_keys, f"keys_present={ok_keys}")

    # ------------------------------------------------------------------
    # EVAL-16: Corporate western-keynote brand deck renders diagram slides cleanly
    # ------------------------------------------------------------------
    brand_spec = _base_spec(
        style_id="western-keynote",
        extra_brand={
            "brand_kit_path": "skills/slide-slop/brands/kaopiz.yaml",
            "corporate_theme": "ndr-light-2026",
            "surface_mode": "light",
        },
    )
    brand_spec["slides"] = [
        {"index": 1, "layout": "corp_cover", "section": "2026", "title": "Báo cáo năng lực nền tảng", "subtitle": "Kiểm chứng diagram engine"},
    ]
    brand_spec = dp.inject_slide_into_spec(brand_spec, plan_bar)
    brand_spec = dp.inject_slide_into_spec(brand_spec, plan_fw)
    brand_spec_path = RENDER_DIR / "eval16_corp_spec.json"
    brand_spec_path.write_text(json.dumps(brand_spec, ensure_ascii=False, indent=2), encoding="utf-8")
    brand_pptx = RENDER_DIR / "eval16_corp.pptx"
    pa.build_pptx(brand_spec, out_path=str(brand_pptx))
    brand_html = RENDER_DIR / "eval16_corp.html"
    ha.build_preview(brand_spec, out_html=brand_html)
    insp_corp = _inspect_rendered(brand_pptx, brand_html)
    ok_corp = (
        insp_corp["overflow"] == 0
        and insp_corp["grad_fill"] == 0
        and insp_corp["slides"] == 3
        and insp_corp["html"]["external_refs"] == 0
        and insp_corp["html"]["gradients"] == 0
    )
    record("EVAL-16_CORPORATE_DIAGRAM_RENDER", ok_corp,
           f"slides={insp_corp['slides']} overflow={insp_corp['overflow']} grad={insp_corp['grad_fill']} html_ext={insp_corp['html']['external_refs']}")

    # ------------------------------------------------------------------
    # EVAL-17: Vertical bar time series (year column must NOT be read as measure)
    # ------------------------------------------------------------------
    vert_src = _write(FIX_DIR / "vertical_input.md", """# Tăng trưởng doanh thu theo năm

| Năm | Doanh thu (tỷ VND) |
| --- | --- |
| 2022 | 40 |
| 2023 | 68 |
| 2024 | 95 |
| 2025 | 120 |
""")
    plan_vb = dp.plan_diagram(raw_text=vert_src.read_text(encoding="utf-8"), source_file_name=vert_src.name)
    res_vb = _render_and_audit("eval17_vertical_bar", plan_vb, vert_src, None)
    ok_vb = (
        plan_vb["suitable_for_diagram"] is True
        and plan_vb["recommended_visual"] == "vertical_bar"
        and plan_vb["diagram_draft"]["chart"]["values"] == [40.0, 68.0, 95.0, 120.0]
        and plan_vb["diagram_draft"]["chart"]["unit"] == "tỷ VND"
        and res_vb["audit"]["hard_gate_count"] == 0
        and res_vb["inspection"]["overflow"] == 0
        and res_vb["inspection"]["grad_fill"] == 0
    )
    record("EVAL-17_VERTICAL_BAR_TIME_SERIES", ok_vb,
           f"visual={plan_vb['recommended_visual']} values={plan_vb.get('diagram_draft', {}).get('chart', {}).get('values')} audit={res_vb['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-18: Pillars explicit request + render
    # ------------------------------------------------------------------
    pillars_src = _write(FIX_DIR / "pillars_input.md", """# Bốn trụ cột năng lực nền tảng

1. AI Platform: Hạ tầng suy luận và mô hình
2. Cloud Ops: Vận hành đa đám mây
3. Product Studio: Phát triển sản phẩm số
4. Security Suite: Bảo mật và tuân thủ
""")
    plan_pil = dp.plan_diagram(
        raw_text=pillars_src.read_text(encoding="utf-8"),
        requested_visual="pillars",
        source_file_name=pillars_src.name,
    )
    res_pil = _render_and_audit("eval18_pillars", plan_pil, pillars_src, None)
    ok_pil = (
        plan_pil["suitable_for_diagram"] is True
        and plan_pil["recommended_visual"] == "pillars"
        and len(plan_pil["diagram_draft"]["pillars"]) == 4
        and res_pil["audit"]["hard_gate_count"] == 0
        and res_pil["inspection"]["overflow"] == 0
    )
    record("EVAL-18_PILLARS_REQUEST", ok_pil,
           f"visual={plan_pil['recommended_visual']} pillars={len(plan_pil.get('diagram_draft', {}).get('pillars', []))} audit={res_pil['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-19: >6 categories -> blocking too_many_categories clarification
    # ------------------------------------------------------------------
    many_src = _write(FIX_DIR / "too_many_input.md", """# Doanh thu theo 8 mảng

| Mảng | Doanh thu (tỷ VND) |
| --- | --- |
| A1 | 10 |
| A2 | 20 |
| A3 | 30 |
| A4 | 40 |
| A5 | 50 |
| A6 | 60 |
| A7 | 70 |
| A8 | 80 |
""")
    plan_many = dp.plan_diagram(raw_text=many_src.read_text(encoding="utf-8"), source_file_name=many_src.name)
    q_many = [q["field"] for q in plan_many["clarifications"] if q.get("blocking")]
    ok_many = (
        plan_many["blocking"] is True
        and plan_many["suitable_for_diagram"] is False
        and "too_many_categories" in q_many
    )
    record("EVAL-19_TOO_MANY_CATEGORIES_CLARIFY", ok_many,
           f"blocking={plan_many['blocking']} fields={q_many}")

    # ------------------------------------------------------------------
    # EVAL-20: Mixed units on same axis -> blocking clarification (no forced chart)
    # ------------------------------------------------------------------
    mixed_src = _write(FIX_DIR / "mixed_units_input.md", """# Hiệu quả vận hành tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Nhân sự | 85 người |
| Tăng trưởng | 24% |
| Doanh thu | 120 tỷ VND |
""")
    plan_mix = dp.plan_diagram(raw_text=mixed_src.read_text(encoding="utf-8"), source_file_name=mixed_src.name)
    q_mix = [q["field"] for q in plan_mix["clarifications"] if q.get("blocking")]
    ok_mix = (
        plan_mix["blocking"] is True
        and plan_mix["suitable_for_diagram"] is False
        and "chart_type" in q_mix
    )
    record("EVAL-20_MIXED_UNITS_CLARIFY", ok_mix,
           f"blocking={plan_mix['blocking']} fields={q_mix}")

    # ------------------------------------------------------------------
    # EVAL-21: Evidence metric mismatch even when alternate value exists in source -> SLIDE-FACT-01
    # ------------------------------------------------------------------
    spec_swap = copy.deepcopy(res_bar["spec"])
    spec_swap["slides"][-1]["chart"]["values"][0] = 95.0
    spec_swap["slides"][-1]["chart"]["display_values"][0] = "95 tỷ VND"
    spec_swap_path = _write(FIX_DIR / "spec_swap_metric.json", json.dumps(spec_swap, ensure_ascii=False, indent=2))
    audit_swap = caf.run_audit(spec_path=spec_swap_path, source_path=bar_src, evidence_path=ev_dir)
    ok_swap = (
        audit_swap["status"] == "BLOCKED"
        and "SLIDE-FACT-01" in audit_swap["findings_by_rule"]
        and audit_swap["score"]["verdict"] == "BLOCKED"
    )
    record("EVAL-21_EVIDENCE_MISMATCH_BLOCKED", ok_swap,
           f"status={audit_swap['status']} rules={audit_swap['findings_by_rule']} score={audit_swap['score']['final_score']}")

    # ------------------------------------------------------------------
    # EVAL-22: Blocking plan refuses injection (clarification protocol enforced)
    # ------------------------------------------------------------------
    blocked_inject_refused = False
    try:
        dp.inject_slide_into_spec(_base_spec(), plan_conf)
    except ValueError:
        blocked_inject_refused = True
    record("EVAL-22_BLOCKING_PLAN_REFUSES_INJECT", blocked_inject_refused,
           f"refused={blocked_inject_refused}")

    # ------------------------------------------------------------------
    # EVAL-23: Explicit table fallback renders cleanly
    # ------------------------------------------------------------------
    plan_tbl = dp.plan_diagram(
        raw_text=mixed_src.read_text(encoding="utf-8"),
        requested_visual="table",
        source_file_name=mixed_src.name,
    )
    res_tbl = _render_and_audit("eval23_table", plan_tbl, mixed_src, None)
    ok_tbl = (
        plan_tbl["suitable_for_diagram"] is True
        and plan_tbl["recommended_visual"] == "table"
        and plan_tbl["diagram_draft"]["layout"] == "diagram_table"
        and res_tbl["audit"]["hard_gate_count"] == 0
        and res_tbl["inspection"]["overflow"] == 0
        and res_tbl["inspection"]["grad_fill"] == 0
    )
    record("EVAL-23_TABLE_FALLBACK_RENDER", ok_tbl,
           f"visual={plan_tbl['recommended_visual']} audit={res_tbl['audit']['status']} overflow={res_tbl['inspection']['overflow']}")

    # ------------------------------------------------------------------
    # EVAL-24: Primary kit Mermaid flowchart (branching + diamond) native PTX + SVG
    # ------------------------------------------------------------------
    m_flow_branch = _write(FIX_DIR / "mermaid_flow_branch.md", """# Quy trình duyệt hồ sơ doanh nghiệp

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Tiếp nhận hồ sơ]
    B --> C{Đủ điều kiện?}
    C -->|Có| D[(Lưu kho dữ liệu)]
    C -->|Không| E[Bổ sung hồ sơ]
    E --> B
```
""")
    plan_mfc = dp.plan_diagram(raw_text=m_flow_branch.read_text(encoding="utf-8"), source_file_name=m_flow_branch.name)
    res_mfc = _render_and_audit("eval24_mermaid_flowchart", plan_mfc, m_flow_branch, None)
    ok_mfc = (
        plan_mfc["suitable_for_diagram"] is True
        and plan_mfc["recommended_visual"] == "flowchart"
        and plan_mfc["diagram_draft"]["layout"] == "diagram_flowchart"
        and plan_mfc["mermaid_ir"]["diagram_type"] == "flowchart"
        and bool(plan_mfc["mermaid_ir"]["source"])
        and res_mfc["audit"]["hard_gate_count"] == 0
        and res_mfc["inspection"]["overflow"] == 0
        and res_mfc["inspection"]["grad_fill"] == 0
        and res_mfc["inspection"]["glue_count"] >= 1
        and res_mfc["inspection"]["html"]["has_svg"]
        and res_mfc["inspection"]["html"]["external_refs"] == 0
    )
    record("EVAL-24_MERMAID_FLOWCHART_BRANCH", ok_mfc,
           f"visual={plan_mfc['recommended_visual']} nodes={len(plan_mfc['diagram_draft']['flowchart']['nodes'])} glue={res_mfc['inspection']['glue_count']} svg={res_mfc['inspection']['html']['has_svg']} audit={res_mfc['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-25: Mermaid xychart-beta + evidence VERIFIED
    # ------------------------------------------------------------------
    m_xychart = _write(FIX_DIR / "mermaid_xychart.md", """```mermaid
xychart-beta horizontal
    title "Doanh thu nền tảng theo dịch vụ"
    x-axis ["Nền tảng AI", "Cloud Ops", "Product Studio", "Security Suite"]
    y-axis "Doanh thu (tỷ VND)" 0 --> 120
    bar [120, 95, 68, 54]
```
""")
    plan_mxc = dp.plan_diagram(raw_text=m_xychart.read_text(encoding="utf-8"), evidence_path=ev_dir, source_file_name=m_xychart.name)
    res_mxc = _render_and_audit("eval25_mermaid_xychart", plan_mxc, m_xychart, ev_dir)
    ok_mxc = (
        plan_mxc["suitable_for_diagram"] is True
        and plan_mxc["recommended_visual"] == "horizontal_bar"
        and plan_mxc["evidence_status"] == "VERIFIED"
        and plan_mxc["diagram_draft"]["chart"]["values"] == [120.0, 95.0, 68.0, 54.0]
        and plan_mxc["diagram_draft"]["chart"]["unit"] == "tỷ VND"
        and res_mxc["audit"]["hard_gate_count"] == 0
        and res_mxc["inspection"]["overflow"] == 0
    )
    record("EVAL-25_MERMAID_XYCHART_EVIDENCE", ok_mxc,
           f"visual={plan_mxc['recommended_visual']} state={plan_mxc['evidence_status']} audit={res_mxc['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-26: Mermaid timeline
    # ------------------------------------------------------------------
    m_timeline = _write(FIX_DIR / "mermaid_timeline.md", """```mermaid
timeline
    title Lộ trình phát triển
    2022 : Thành lập trung tâm R&D tại Hà Nội
    2023 : Ra mắt nền tảng NDR v1.0
    2024 : Mở rộng sang thị trường Nhật Bản
```
""")
    plan_mtl = dp.plan_diagram(raw_text=m_timeline.read_text(encoding="utf-8"), source_file_name=m_timeline.name)
    res_mtl = _render_and_audit("eval26_mermaid_timeline", plan_mtl, m_timeline, None)
    ok_mtl = (
        plan_mtl["suitable_for_diagram"] is True
        and plan_mtl["recommended_visual"] == "timeline"
        and len(plan_mtl["diagram_draft"]["milestones"]) == 3
        and plan_mtl["mermaid_ir"]["diagram_type"] == "timeline"
        and res_mtl["audit"]["hard_gate_count"] == 0
    )
    record("EVAL-26_MERMAID_TIMELINE", ok_mtl,
           f"visual={plan_mtl['recommended_visual']} milestones={len(plan_mtl.get('diagram_draft', {}).get('milestones', []))} audit={res_mtl['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-27: Mermaid quadrantChart quadrant mapping correctness
    # ------------------------------------------------------------------
    m_quadrant = _write(FIX_DIR / "mermaid_quadrant.md", """```mermaid
quadrantChart
    title Ma trận định vị giải pháp
    x-axis Thấp --> Cao
    y-axis Thấp --> Cao
    quadrant-1 Dẫn đầu
    quadrant-2 Tối ưu chi phí
    quadrant-3 Cần cải thiện
    quadrant-4 Thách thức
    Nền tảng AI: [0.8, 0.8]
    Cloud Ops: [0.7, 0.6]
    Product Studio: [0.2, 0.75]
    Security Suite: [0.25, 0.25]
```
""")
    plan_mqc = dp.plan_diagram(raw_text=m_quadrant.read_text(encoding="utf-8"), source_file_name=m_quadrant.name)
    res_mqc = _render_and_audit("eval27_mermaid_quadrant", plan_mqc, m_quadrant, None)
    qs = (plan_mqc.get("diagram_draft") or {}).get("quadrants") or []
    ok_mqc = (
        plan_mqc["suitable_for_diagram"] is True
        and plan_mqc["recommended_visual"] == "matrix_2x2"
        and len(qs) == 4
        and qs[0]["name"] == "Tối ưu chi phí" and qs[0]["players"] == ["Product Studio"]
        and qs[1]["name"] == "Dẫn đầu" and "Nền tảng AI" in qs[1]["players"] and "Cloud Ops" in qs[1]["players"]
        and qs[2]["name"] == "Cần cải thiện" and qs[2]["players"] == ["Security Suite"]
        and res_mqc["audit"]["hard_gate_count"] == 0
    )
    record("EVAL-27_MERMAID_QUADRANT_MAPPING", ok_mqc,
           f"q0={qs[0]['name'] if qs else None} q1={qs[1]['name'] if len(qs)>1 else None} audit={res_mqc['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-28: Mermaid cycle flowchart + directives -> flywheel
    # ------------------------------------------------------------------
    m_cycle = _write(FIX_DIR / "mermaid_cycle.md", """```mermaid
%% visual: flywheel
%% center: Nền tảng NDR
flowchart LR
    F1["Thu hút khách hàng mới"] --> F2["Triển khai nhanh"] --> F3["Giữ chân khách hàng"] --> F4["Giới thiệu đối tác"] --> F1
```
""")
    plan_mcy = dp.plan_diagram(raw_text=m_cycle.read_text(encoding="utf-8"), source_file_name=m_cycle.name)
    res_mcy = _render_and_audit("eval28_mermaid_flywheel", plan_mcy, m_cycle, None)
    ok_mcy = (
        plan_mcy["suitable_for_diagram"] is True
        and plan_mcy["recommended_visual"] == "flywheel"
        and plan_mcy["diagram_draft"]["flywheel_center"] == "Nền tảng NDR"
        and len(plan_mcy["diagram_draft"]["flywheel_nodes"]) == 4
        and plan_mcy["mermaid_ir"]["directives"].get("center") == "Nền tảng NDR"
        and res_mcy["audit"]["hard_gate_count"] == 0
    )
    record("EVAL-28_MERMAID_CYCLE_FLYWHEEL", ok_mcy,
           f"visual={plan_mcy['recommended_visual']} center={plan_mcy.get('diagram_draft', {}).get('flywheel_center')} audit={res_mcy['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-29: Invalid Mermaid syntax -> blocking clarification, no injection
    # ------------------------------------------------------------------
    m_bad = _write(FIX_DIR / "mermaid_invalid.md", """```mermaid
flowchart LR
    A -->
```
""")
    plan_mbad = dp.plan_diagram(raw_text=m_bad.read_text(encoding="utf-8"), source_file_name=m_bad.name)
    bad_fields = [q["field"] for q in plan_mbad["clarifications"] if q.get("blocking")]
    bad_refused = False
    try:
        dp.inject_slide_into_spec(_base_spec(), plan_mbad)
    except ValueError:
        bad_refused = True
    ok_mbad = (
        plan_mbad["blocking"] is True
        and plan_mbad["suitable_for_diagram"] is False
        and "mermaid_syntax" in bad_fields
        and bad_refused
    )
    record("EVAL-29_MERMAID_INVALID_SYNTAX_BLOCK", ok_mbad, f"fields={bad_fields} refused={bad_refused}")

    # ------------------------------------------------------------------
    # EVAL-30: Unsupported Mermaid type -> blocking clarification
    # ------------------------------------------------------------------
    m_unsup = _write(FIX_DIR / "mermaid_unsupported.md", """```mermaid
sequenceDiagram
    Alice->>Bob: Hello
```
""")
    plan_mun = dp.plan_diagram(raw_text=m_unsup.read_text(encoding="utf-8"), source_file_name=m_unsup.name)
    unsup_fields = [q["field"] for q in plan_mun["clarifications"] if q.get("blocking")]
    ok_mun = (
        plan_mun["blocking"] is True
        and plan_mun["suitable_for_diagram"] is False
        and "chart_type" in unsup_fields
    )
    record("EVAL-30_MERMAID_UNSUPPORTED_TYPE_BLOCK", ok_mun, f"fields={unsup_fields}")

    # ------------------------------------------------------------------
    # EVAL-31: Mermaid classDef purple slop override -> brand palette, warning not blocked
    # ------------------------------------------------------------------
    m_style = _write(FIX_DIR / "mermaid_style_override.md", """```mermaid
flowchart LR
    classDef bad fill:#8b5cf6,stroke:#7c3aed,color:#fff
    A[Khảo sát hiện trạng]:::bad --> B[Triển khai staging]
```
""")
    plan_mst = dp.plan_diagram(raw_text=m_style.read_text(encoding="utf-8"), source_file_name=m_style.name)
    res_mst = _render_and_audit("eval31_mermaid_style_override", plan_mst, m_style, None)
    ok_mst = (
        plan_mst["suitable_for_diagram"] is True
        and any(d.get("code") == "MM-STYLE-OVERRIDE" for d in plan_mst["mermaid_ir"]["diagnostics"])
        and res_mst["audit"]["hard_gate_count"] == 0
        and "SLIDE-DIAG-04" in res_mst["audit"]["findings_by_rule"]
        and res_mst["inspection"]["purple_hex_count"] == 0
        and res_mst["inspection"]["grad_fill"] == 0
    )
    record("EVAL-31_MERMAID_STYLE_OVERRIDE", ok_mst,
           f"rules={res_mst['audit']['findings_by_rule']} purple_hex={res_mst['inspection']['purple_hex_count']} audit={res_mst['audit']['status']}")

    # ------------------------------------------------------------------
    # EVAL-32: xychart line-only blocked (NO_EXTRAPOLATION)
    # ------------------------------------------------------------------
    m_line = _write(FIX_DIR / "mermaid_xychart_line.md", """```mermaid
xychart-beta
    x-axis [Q1, Q2, Q3]
    y-axis "Doanh thu (tỷ VND)" 0 --> 100
    line [10, 40, 80]
```
""")
    plan_mln = dp.plan_diagram(raw_text=m_line.read_text(encoding="utf-8"), source_file_name=m_line.name)
    line_fields = [q["field"] for q in plan_mln["clarifications"] if q.get("blocking")]
    ok_mln = (
        plan_mln["blocking"] is True
        and plan_mln["suitable_for_diagram"] is False
        and "chart_type" in line_fields
    )
    record("EVAL-32_MERMAID_XYCHART_LINE_BLOCK", ok_mln, f"fields={line_fields}")

    # ------------------------------------------------------------------
    # EVAL-33: Canonical mermaid_source roundtrip + AST to_dict/from_dict for heuristic drafts
    # ------------------------------------------------------------------
    rt_ok = True
    rt_types: dict[str, str] = {}
    for label, pl in (("bar", plan_bar), ("timeline", plan_tl), ("pipeline", plan_pl), ("funnel", plan_fn), ("matrix", plan_mx), ("flywheel", plan_fw), ("pillars", plan_pil)):
        msrc = (pl.get("diagram_draft") or {}).get("mermaid_source") or ""
        doc = ma.parse_mermaid(msrc)
        errs = [d for d in doc.diagnostics if d.severity == "ERROR"]
        rt_types[label] = doc.diagram_type
        if not msrc or errs:
            rt_ok = False
            record(f"RT_DEBUG_{label}", False, f"type={doc.diagram_type} errs={[e.message for e in errs]}")
    # AST serialization roundtrip
    doc_fc = ma.parse_mermaid(m_flow_branch.read_text(encoding="utf-8").split("```mermaid")[1].split("```")[0])
    doc_fc2 = ma.MermaidDocument.from_dict(doc_fc.to_dict())
    if len(doc_fc2.nodes) != len(doc_fc.nodes) or len(doc_fc2.edges) != len(doc_fc.edges) or doc_fc2.diagram_type != doc_fc.diagram_type:
        rt_ok = False
    record("EVAL-33_MERMAID_ROUNDTRIP_AST", rt_ok, f"types={rt_types}")

    # ------------------------------------------------------------------
    # EVAL-34: Fabricated node label in flowchart -> SLIDE-FACT-15 hard gate
    # ------------------------------------------------------------------
    spec_fc_mut = copy.deepcopy(res_mfc["spec"])
    spec_fc_mut["slides"][-1]["flowchart"]["nodes"][1]["label"] = "Bước bịa đặt XYZ"
    spec_fc_mut_path = _write(FIX_DIR / "spec_fc_fabricated.json", json.dumps(spec_fc_mut, ensure_ascii=False, indent=2))
    audit_fc_mut = caf.run_audit(spec_path=spec_fc_mut_path, source_path=m_flow_branch)
    ok_fc_mut = (
        audit_fc_mut["status"] == "BLOCKED"
        and "SLIDE-FACT-15" in audit_fc_mut["findings_by_rule"]
        and audit_fc_mut["score"]["verdict"] == "BLOCKED"
    )
    record("EVAL-34_FLOWCHART_FABRICATION_BLOCKED", ok_fc_mut,
           f"status={audit_fc_mut['status']} rules={audit_fc_mut['findings_by_rule']}")

    # ------------------------------------------------------------------
    # EVAL-35: Flowchart edges fabricated from plain unordered text -> SLIDE-FACT-15
    # ------------------------------------------------------------------
    plain_src = _write(FIX_DIR / "plain_unordered.md", "Hệ thống gồm Bước Một, Bước Hai và Bước Ba hoạt động độc lập.\n")
    spec_unord = _base_spec()
    spec_unord["slides"].append({
        "index": 2, "layout": "diagram_flowchart", "title": "Sơ đồ luồng",
        "flowchart": {
            "direction": "LR",
            "nodes": [
                {"id": "A", "label": "Bước Một", "shape": "rect"},
                {"id": "B", "label": "Bước Hai", "shape": "rect"},
                {"id": "C", "label": "Bước Ba", "shape": "rect"},
            ],
            "edges": [{"source": "A", "target": "B"}, {"source": "B", "target": "C"}],
        },
        "source_citation": "Nguồn: User-provided input (UNVERIFIED)",
        "evidence_state": "UNVERIFIED",
    })
    spec_unord_path = _write(FIX_DIR / "spec_unordered_edges.json", json.dumps(spec_unord, ensure_ascii=False, indent=2))
    audit_unord = caf.run_audit(spec_path=spec_unord_path, source_path=plain_src)
    ok_unord = (
        audit_unord["status"] == "BLOCKED"
        and "SLIDE-FACT-15" in audit_unord["findings_by_rule"]
    )
    record("EVAL-35_FLOWCHART_INVENTED_RELATION_BLOCKED", ok_unord,
           f"status={audit_unord['status']} rules={audit_unord['findings_by_rule']}")

    # HTML preview regressions: verify rendered elements, not shared CSS declarations.
    def html_case(**slide_data: Any) -> tuple[str, set[str]]:
        spec = _base_spec()
        spec["slides"][0].update(slide_data)
        markup = ha.render_html(spec)
        parser = _RenderedMarkup()
        parser.feed(markup)
        return markup, parser.classes

    for chart_type in ("bar", "column"):
        chart_html, classes = html_case(unit="tỷ VND", chart={
            "type": chart_type, "labels": ["A", "B"], "values": [10, 95],
            "display_values": ["10%", "95 tỷ VND"],
        })
        record(f"EVAL-36_HTML_CHART_ALIAS_{chart_type.upper()}",
               "chart-vertical" in classes and "chart-warning" not in classes
               and ">10%</text>" in chart_html and ">95 tỷ VND</text>" in chart_html
               and "<figcaption>tỷ VND</figcaption>" in chart_html,
               "legacy type, slide-level unit, exact display values")
    _, empty_classes = html_case(unit="cases", chart={})
    _, empty_diagram_classes = html_case(layout="diagram_horizontal_bar", unit="cases", chart={})
    record("EVAL-37_HTML_EMPTY_CHART", all(not ({"chart-warning", "native-chart-wrap"} & classes)
                                           for classes in (empty_classes, empty_diagram_classes)),
           "empty charts must not render marks or warning markup")
    float_html, float_classes = html_case(layout="diagram_horizontal_bar", chart={
        "labels": ["A", "B", "C"], "values": [1 / 3, 0, -2], "display_values": ["mismatched"],
    })
    record("EVAL-38_HTML_FLOAT_LABEL", "chart-horizontal" in float_classes
           and "chart-warning" not in float_classes and ">0.333333</text>" in float_html
           and ">-2</text>" in float_html and float_html.count('class="chart-mark chart-cat-') == 2,
           "format float fallback without changing zero/negative geometry")
    kpi_html, kpi_classes = html_case(layout="diagram_horizontal_bar", chart={
        "labels": ["A"], "values": [10], "display_values": ["10%"],
    }, metrics=[{"label": f"fixture-kpi-{i}", "value": i} for i in range(1, 6)])
    record("EVAL-39_HTML_KPI_CAP", "chart-horizontal" in kpi_classes and ">10%</text>" in kpi_html
           and kpi_html.count('class="kpi-mini"') == 4 and "fixture-kpi-4" in kpi_html
           and "fixture-kpi-5" not in kpi_html and "4/5" in kpi_html and "chart-warning" in kpi_classes,
           "render the first four KPIs and disclose the omitted KPI")

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    summary = {
        "overall_status": "PASS" if passed == total else "FAIL",
        "passed": passed,
        "total": total,
        "results": results,
    }
    report_path = OUT_DIR / "eval_report.json"
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[SUMMARY] {passed}/{total} passed | report={report_path}")
    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    main()
