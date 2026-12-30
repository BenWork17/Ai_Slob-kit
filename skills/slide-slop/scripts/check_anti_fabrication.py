"""Anti-Fabrication verifier for slide-slop (SLIDE-FACT-01..18 + SLIDE-DIAG-01..02).

Audits a slide_spec.json (and optionally rendered .pptx text) against:
- Source input text (`--source`)
- Evidence files/directory (`--evidence`)
- Diagram plan & clarifications (`--plan`)
- Rules in `skills/slide-slop/references/anti_fabrication_rules.yaml`

Outputs:
- `.anti-slop/anti_fab_report.json` (full audit + 3-tier Slop Score via core/score_engine.py)
- `.anti-slop/slop_findings.json` (compatible with schemas/slop_findings.schema.json)

Usage:
    python skills/slide-slop/scripts/check_anti_fabrication.py \
        --spec .anti-slop/slide_spec_with_diagram.json \
        --source input.md --evidence evidence_dir \
        --plan .anti-slop/diagram_plan.json \
        --out .anti-slop/anti_fab_report.json \
        --findings-out .anti-slop/slop_findings.json \
        --strict
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
for _p in (str(ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import diagram_planner as dp  # noqa: E402
import mermaid_adapter as ma  # noqa: E402
from core.score_engine import compute_score  # noqa: E402

AF_RULES_PATH = SKILL_DIR / "references" / "anti_fabrication_rules.yaml"

PLACEHOLDER_RE = re.compile(r"\[cần\s+bổ\s+sung[^\]]*\]", re.IGNORECASE)
FORBIDDEN_AXIS_RE = re.compile(r"indexed\s+units?|(?<![a-z0-9])x\s*100(?![a-z0-9])|×\s*100|\*\s*100", re.IGNORECASE)
STRUCTURED_ORDER_RE = re.compile(
    r"(?:-->|->|→|=>|⟶|==>|-\.->|"
    r"^\s*\d+[.)]\s+|"
    r"(?:Bước|Step|Giai\s*đoạn|Phase|Tầng|Layer|Stage|GĐ)\s*\d+|"
    r"\b(?:sau\s*đó|tiếp\s*theo|đầu\s*tiên|trước\s*tiên|kế\s*tiếp|cuối\s*cùng|first|then|next|finally|followed\s+by)\b)",
    re.IGNORECASE | re.MULTILINE,
)

DIAGRAM_LAYOUTS = {
    "diagram_horizontal_bar", "diagram_vertical_bar", "diagram_timeline",
    "diagram_pipeline", "diagram_funnel", "diagram_matrix", "diagram_flywheel",
    "diagram_pillars", "diagram_table", "diagram_flowchart",
    "ndr_chart", "ndr_platform", "ndr_stack", "ndr_flywheel",
    "corp_market_funnel", "corp_architecture", "corp_matrix", "corp_kpi_dashboard",
    "chart", "metric_chart", "pillars",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _finding(rule_id: str, category: str, severity: str, layer: str, location: str, message: str, penalty: float | None = None) -> dict[str, Any]:
    f: dict[str, Any] = {
        "rule_id": rule_id,
        "category": category,
        "severity": severity,
        "layer": layer,
        "location": location,
        "message": message,
    }
    if penalty is not None:
        f["penalty"] = penalty
    return f


def _load_source_corpus(source_path: str | Path, evidence_path: str | Path | None) -> dict[str, Any]:
    src = Path(source_path)
    if not src.exists():
        raise FileNotFoundError(f"Source file not found: {src}")
    source_text = src.read_text(encoding="utf-8", errors="ignore")
    evidence = dp.load_evidence(evidence_path)
    ev_text = "\n".join(evidence.get("texts") or [])
    file_names = " ".join(Path(x).name for x in (evidence.get("files") or []))
    all_text = "\n".join([source_text, ev_text, file_names])
    norm = dp._norm_text(all_text)
    ascii_blob = dp._strip_accents(all_text)
    nums = dp._extract_all_numbers(all_text)
    values = {round(float(n["value"]), 6) for n in nums}
    percents = {round(float(n["value"]), 6) for n in nums if n.get("unit") == "%"}
    has_total_cue = bool(re.search(r"(?i)(\btổng\b|\btotal\b|\bout\s+of\b|\btrong\s+tổng\b|mẫu\s+số|/\s*\d+|trên\s+\d+)", all_text))
    return {
        "source_path": str(src),
        "source_name": src.name,
        "source_text": source_text,
        "evidence": evidence,
        "evidence_provided": bool(evidence.get("provided")),
        "evidence_missing_path": bool(evidence.get("missing_path")),
        "evidence_files": [Path(x).name for x in (evidence.get("files") or [])],
        "evidence_facts": evidence.get("facts") or [],
        "all_text": all_text,
        "norm": norm,
        "ascii": ascii_blob,
        "values": values,
        "percents": percents,
        "has_total_cue": has_total_cue,
    }


def _num_in_corpus(val: float, corpus: dict[str, Any]) -> bool:
    for sv in corpus["values"]:
        tol = max(1e-6, 0.0001 * max(abs(val), abs(sv)))
        if abs(val - sv) <= tol:
            return True
    return False


def _pct_in_corpus(val: float, corpus: dict[str, Any]) -> bool:
    for sv in corpus["percents"]:
        tol = max(1e-6, 0.0001 * max(abs(val), abs(sv)))
        if abs(val - sv) <= tol:
            return True
    return False


def _collect_slide_items(sl: dict[str, Any]) -> list[tuple[str, str]]:
    """Collect visible text items as (field_path, text) tuples."""
    items: list[tuple[str, str]] = []

    scalar_fields = (
        "title", "subtitle", "section", "callout", "chart_title", "timeline_label",
        "flywheel_center", "x_low", "x_high", "y_low", "y_high", "x_axis", "y_axis",
        "left_title", "right_title", "highlight_line",
    )
    for k in scalar_fields:
        v = sl.get(k)
        if v not in (None, ""):
            items.append((k, str(v)))

    for k in ("bullets", "paragraphs", "pipeline", "left_bullets", "right_bullets", "solution_bullets"):
        for i, b in enumerate(sl.get(k) or []):
            if str(b).strip():
                items.append((f"{k}[{i}]", str(b)))

    hm = sl.get("hero_metric")
    if isinstance(hm, dict):
        for k in ("value", "label"):
            if hm.get(k) not in (None, ""):
                items.append((f"hero_metric.{k}", str(hm[k])))

    for i, m in enumerate(sl.get("metrics") or []):
        if isinstance(m, dict):
            for k in ("value", "label", "delta"):
                if m.get(k) not in (None, ""):
                    items.append((f"metrics[{i}].{k}", str(m[k])))

    for i, m in enumerate(sl.get("tiles") or []):
        if isinstance(m, dict):
            for k in ("eyebrow", "value", "label", "delta", "title", "detail"):
                if m.get(k) not in (None, ""):
                    items.append((f"tiles[{i}].{k}", str(m[k])))

    chart = sl.get("chart")
    if isinstance(chart, dict):
        if chart.get("chart_title"):
            items.append(("chart.chart_title", str(chart["chart_title"])))
        if chart.get("unit"):
            items.append(("chart.unit", str(chart["unit"])))
        for i, lb in enumerate(chart.get("labels") or []):
            items.append((f"chart.labels[{i}]", str(lb)))
        for i, dv in enumerate(chart.get("display_values") or []):
            items.append((f"chart.display_values[{i}]", str(dv)))

    tbl = sl.get("table")
    if isinstance(tbl, dict):
        for i, h in enumerate(tbl.get("headers") or []):
            items.append((f"table.headers[{i}]", str(h)))
        for r_i, row in enumerate(tbl.get("rows") or []):
            for c_i, cell in enumerate(row):
                items.append((f"table.rows[{r_i}][{c_i}]", str(cell)))

    for i, ms in enumerate(sl.get("milestones") or []):
        if isinstance(ms, dict):
            for k in ("year", "name", "detail"):
                if ms.get(k) not in (None, ""):
                    items.append((f"milestones[{i}].{k}", str(ms[k])))

    for i, st in enumerate(sl.get("stages") or sl.get("steps") or []):
        if isinstance(st, dict):
            for k in ("name", "detail"):
                if st.get(k) not in (None, ""):
                    items.append((f"stages[{i}].{k}", str(st[k])))
        elif str(st).strip():
            items.append((f"stages[{i}]", str(st)))

    for i, t in enumerate(sl.get("funnel") or sl.get("tiers") or []):
        if isinstance(t, dict):
            for k in ("name", "detail", "value"):
                if t.get(k) not in (None, ""):
                    items.append((f"funnel[{i}].{k}", str(t[k])))

    for i, q in enumerate(sl.get("quadrants") or []):
        if isinstance(q, dict):
            if q.get("name"):
                items.append((f"quadrants[{i}].name", str(q["name"])))
            pl = q.get("players")
            if isinstance(pl, list):
                for j, p in enumerate(pl):
                    if str(p).strip():
                        items.append((f"quadrants[{i}].players[{j}]", str(p)))
            elif pl:
                items.append((f"quadrants[{i}].players", str(pl)))

    for i, n in enumerate(sl.get("flywheel_nodes") or []):
        if isinstance(n, dict):
            if n.get("label") or n.get("name"):
                items.append((f"flywheel_nodes[{i}]", str(n.get("label") or n.get("name"))))
        elif str(n).strip():
            items.append((f"flywheel_nodes[{i}]", str(n)))

    for i, p in enumerate(sl.get("pillars") or []):
        if isinstance(p, dict):
            for k in ("name", "detail", "tags"):
                if p.get(k) not in (None, ""):
                    items.append((f"pillars[{i}].{k}", str(p[k])))
        elif str(p).strip():
            items.append((f"pillars[{i}]", str(p)))

    for s_i, sec in enumerate(sl.get("sections") or []):
        if isinstance(sec, dict):
            if sec.get("heading"):
                items.append((f"sections[{s_i}].heading", str(sec["heading"])))
            for b_i, b in enumerate(sec.get("bullets") or []):
                if str(b).strip():
                    items.append((f"sections[{s_i}].bullets[{b_i}]", str(b)))

    for i, img in enumerate(sl.get("images") or []):
        if isinstance(img, dict) and img.get("caption"):
            items.append((f"images[{i}].caption", str(img["caption"])))

    fc = sl.get("flowchart")
    if isinstance(fc, dict):
        for i, n in enumerate(fc.get("nodes") or []):
            if isinstance(n, dict) and n.get("label"):
                items.append((f"flowchart.nodes[{i}]", str(n["label"])))
        for i, e in enumerate(fc.get("edges") or []):
            if isinstance(e, dict) and e.get("label"):
                items.append((f"flowchart.edges[{i}].label", str(e["label"])))

    return items


def _audit_spec(
    spec: dict[str, Any],
    corpus: dict[str, Any],
    plan: dict[str, Any] | None = None,
    final: bool = False,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    evidence_provided = corpus["evidence_provided"] and not corpus["evidence_missing_path"]
    evidence_facts = corpus["evidence_facts"]

    if corpus["evidence_missing_path"]:
        findings.append(_finding(
            "SLIDE-FACT-11", "citation", "WARNING", "script", "evidence_dir",
            "evidence_dir được khai báo nhưng không tồn tại/không đọc được -> mọi số liệu phải gắn UNVERIFIED.",
        ))

    deck_label_values: dict[str, list[tuple[str, float, str]]] = {}
    has_any_diagram_slide = False

    for s_idx, sl in enumerate(spec.get("slides") or [], start=1):
        loc = f"slide {s_idx}"
        layout = str(sl.get("layout") or "")
        is_diagram = (
            layout in DIAGRAM_LAYOUTS
            or layout.startswith("diagram_")
            or any(k in sl for k in ("chart", "milestones", "stages", "funnel", "quadrants", "flywheel_nodes", "pillars", "table", "flowchart"))
        )
        if layout.startswith("diagram_") or layout in DIAGRAM_LAYOUTS:
            has_any_diagram_slide = True

        items = _collect_slide_items(sl)
        visible_text = "\n".join(t for _, t in items)
        full_for_marker = visible_text + "\n" + str(sl.get("source_citation") or "") + "\n" + str(sl.get("speaker_notes") or "")

        # 1. Placeholders
        for path, text in items:
            if PLACEHOLDER_RE.search(text):
                sev = "CRITICAL" if final else "WARNING"
                layer = "hard_gate" if final else "script"
                findings.append(_finding(
                    "SLIDE-FACT-18", "citation", sev, layer, f"{loc} · {path}",
                    f"Placeholder chưa xử lý: {PLACEHOLDER_RE.search(text).group(0)}",
                ))

        # 2. Forbidden Indexed Units / x100
        if FORBIDDEN_AXIS_RE.search(visible_text):
            findings.append(_finding(
                "SLIDE-FACT-16", "fact", "CRITICAL", "hard_gate", loc,
                "Phát hiện trục/đơn vị bị cấm ('Indexed Units' / 'x100') — vi phạm NO_INVENTED_UNITS_OR_AXES.",
                penalty=100,
            ))

        # 3. Numeric fact audit
        slide_has_numbers = False
        for path, text in items:
            if PLACEHOLDER_RE.search(text):
                continue
            # Ignore stage ordinal labels like "01"/"02" (not included in items anyway)
            nums = dp._extract_all_numbers(text)
            for n in nums:
                slide_has_numbers = True
                val = float(n["value"])
                raw = str(n["raw"])
                unit = n.get("unit", "")
                token = n.get("token", raw)
                is_pct = unit == "%" or "%" in token or "％" in token
                if is_pct:
                    if not _pct_in_corpus(val, corpus):
                        findings.append(_finding(
                            "SLIDE-FACT-16", "fact", "CRITICAL", "hard_gate", f"{loc} · {path}",
                            f"Giá trị % '{token}' không có trong nguồn/evidence hoặc chưa có tổng (mẫu số) rõ ràng để quy đổi.",
                            penalty=100,
                        ))
                    continue
                if not _num_in_corpus(val, corpus):
                    findings.append(_finding(
                        "SLIDE-FACT-10", "fact", "CRITICAL", "hard_gate", f"{loc} · {path}",
                        f"Số liệu '{token}' không tồn tại trong input/evidence (nghi vấn bịa).",
                        penalty=100,
                    ))

        # 4. Chart / funnel / table numeric structure checks
        chart = sl.get("chart")
        if isinstance(chart, dict) and chart.get("values"):
            labels = list(chart.get("labels") or [])
            values = list(chart.get("values") or [])
            disp_vals = list(chart.get("display_values") or [])
            unit = str(chart.get("unit") or sl.get("unit") or "").strip()
            if not unit:
                findings.append(_finding(
                    "SLIDE-FACT-13", "citation", "WARNING", "script", f"{loc} · chart.unit",
                    "Biểu đồ số thiếu đơn vị đo (unit).",
                ))
            else:
                if not dp._grounded_in_source(corpus["norm"], corpus["ascii"], unit):
                    findings.append(_finding(
                        "SLIDE-FACT-16", "fact", "CRITICAL", "hard_gate", f"{loc} · chart.unit",
                        f"Đơn vị '{unit}' không xuất hiện trong nguồn/evidence (nghi vấn bịa đơn vị).",
                        penalty=100,
                    ))
            cite = str(sl.get("source_citation") or chart.get("source_citation") or "").strip()
            if not cite:
                findings.append(_finding(
                    "SLIDE-FACT-13", "citation", "WARNING", "script", f"{loc} · source_citation",
                    "Biểu đồ số thiếu source_citation.",
                ))
            # chart values vs display_values
            if disp_vals and len(disp_vals) == len(values):
                for i, (val, disp) in enumerate(zip(values, disp_vals)):
                    _, dnum, _ = dp._extract_first_number_unit(str(disp))
                    try:
                        vnum = float(val)
                    except Exception:
                        continue
                    if dnum is not None:
                        tol = max(1e-6, 0.0001 * max(abs(vnum), abs(dnum)))
                        if abs(vnum - dnum) > tol:
                            findings.append(_finding(
                                "SLIDE-FACT-12", "fact", "WARNING", "script", f"{loc} · chart[{i}]",
                                f"display_values '{disp}' không khớp values[{i}]={val}.",
                            ))
            # collect label/value pairs for deck consistency + evidence checks
            for i, (lb, val) in enumerate(zip(labels, values)):
                try:
                    vnum = float(val)
                except Exception:
                    continue
                key = dp._strip_accents(dp._clean_label(str(lb)))
                deck_label_values.setdefault(key, []).append((f"slide {s_idx}.chart.{lb}", vnum, unit))
                # Evidence compare
                best = None
                best_sim = 0.0
                for ef in evidence_facts:
                    sim = dp._label_similarity(str(lb), ef["label"])
                    if sim > best_sim:
                        best_sim = sim
                        best = ef
                if best and best_sim >= 0.62:
                    eval_ = float(best["value"])
                    tol = max(1e-6, 0.0001 * max(abs(vnum), abs(eval_)))
                    if abs(vnum - eval_) > tol:
                        findings.append(_finding(
                            "SLIDE-FACT-01", "fact", "CRITICAL", "hard_gate", f"{loc} · chart[{i}]",
                            f"Metric '{lb}' = {val} lệch so với evidence ({best['source']}: {best['raw_value']}).",
                            penalty=100,
                        ))

        if isinstance(sl.get("metrics"), list):
            for i, m in enumerate(sl["metrics"]):
                if not isinstance(m, dict):
                    continue
                raw_val, vnum, unit = dp._extract_first_number_unit(str(m.get("value") or ""))
                if vnum is None:
                    continue
                key = dp._strip_accents(dp._clean_label(str(m.get("label") or "")))
                if key:
                    deck_label_values.setdefault(key, []).append((f"slide {s_idx}.metrics[{i}]", vnum, dp._norm_unit(unit)))

        if isinstance(sl.get("funnel") or sl.get("tiers"), list):
            for i, t in enumerate(sl.get("funnel") or sl.get("tiers") or []):
                if not isinstance(t, dict):
                    continue
                raw_val, vnum, unit = dp._extract_first_number_unit(str(t.get("value") or ""))
                if vnum is None:
                    continue
                unit = dp._norm_unit(t.get("unit") or unit)
                key = dp._strip_accents(dp._clean_label(str(t.get("name") or "")))
                if key:
                    deck_label_values.setdefault(key, []).append((f"slide {s_idx}.funnel[{i}]", vnum, unit))
                if not unit:
                    findings.append(_finding(
                        "SLIDE-FACT-13", "citation", "WARNING", "script", f"{loc} · funnel[{i}]",
                        f"Tầng phễu '{t.get('name')}' thiếu đơn vị đo.",
                    ))

        if isinstance(sl.get("table"), dict):
            tbl = sl["table"]
            for r_i, row in enumerate(tbl.get("rows") or []):
                if not row:
                    continue
                lbl = dp._clean_label(str(row[0]))
                for c_i, cell in enumerate(row[1:], start=1):
                    _, vnum, unit = dp._extract_first_number_unit(str(cell))
                    if vnum is not None and lbl:
                        key = dp._strip_accents(lbl)
                        deck_label_values.setdefault(key, []).append((f"slide {s_idx}.table[{r_i}][{c_i}]", vnum, dp._norm_unit(unit)))

        # 5. Diagram structure grounding (SLIDE-FACT-15)
        if is_diagram:
            # Chart labels
            if isinstance(chart, dict):
                for i, lb in enumerate(chart.get("labels") or []):
                    if str(lb).strip() and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], str(lb)):
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · chart.labels[{i}]",
                            f"Nhãn '{lb}' không xuất hiện trong nguồn (nghi vấn bịa cấu trúc sơ đồ).",
                            penalty=100,
                        ))
            # Milestones
            milestones = sl.get("milestones") or []
            for i, ms in enumerate(milestones):
                if not isinstance(ms, dict):
                    continue
                yr = str(ms.get("year") or "").strip()
                nm = str(ms.get("name") or "").strip()
                if yr and dp.YEAR_RE.fullmatch(yr) and not re.search(rf"(?<!\d){re.escape(yr)}(?!\d)", corpus["all_text"]):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · milestones[{i}].year",
                        f"Năm '{yr}' không có trong nguồn (nghi vấn bịa mốc thời gian).",
                        penalty=100,
                    ))
                if nm and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], nm):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · milestones[{i}].name",
                        f"Mốc '{nm}' không có trong nguồn (nghi vấn bịa sự kiện).",
                        penalty=100,
                    ))
            # Stages
            stages = sl.get("stages") or sl.get("steps") or []
            for i, st in enumerate(stages):
                nm = str(st.get("name") if isinstance(st, dict) else st or "").strip()
                if nm and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], nm):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · stages[{i}]",
                        f"Bước '{nm}' không có trong nguồn (nghi vấn bịa bước quy trình).",
                        penalty=100,
                    ))
            # Funnel tiers
            for i, t in enumerate(sl.get("funnel") or sl.get("tiers") or []):
                if not isinstance(t, dict):
                    continue
                nm = str(t.get("name") or "").strip()
                if nm and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], nm):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · funnel[{i}].name",
                        f"Tầng '{nm}' không có trong nguồn.",
                        penalty=100,
                    ))
            # Matrix
            quads = sl.get("quadrants") or []
            if quads or layout in {"diagram_matrix", "corp_matrix"}:
                for ax_key in ("x_low", "x_high", "y_low", "y_high"):
                    ax_val = str(sl.get(ax_key) or "").strip()
                    if ax_val and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], ax_val):
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · {ax_key}",
                            f"Nhãn trục '{ax_val}' không có trong nguồn (nghi vấn bịa trục ma trận).",
                            penalty=100,
                        ))
                for i, q in enumerate(quads):
                    if not isinstance(q, dict):
                        continue
                    qn = str(q.get("name") or "").strip()
                    if qn and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], qn):
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · quadrants[{i}].name",
                            f"Góc phần tư '{qn}' không có trong nguồn.",
                            penalty=100,
                        ))
                    pl = q.get("players")
                    pl_list = pl if isinstance(pl, list) else ([pl] if pl else [])
                    for j, p in enumerate(pl_list):
                        if str(p).strip() and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], str(p)):
                            findings.append(_finding(
                                "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · quadrants[{i}].players[{j}]",
                                f"Đối tượng '{p}' trong ma trận không có trong nguồn.",
                                penalty=100,
                            ))
            # Flywheel
            for i, n in enumerate(sl.get("flywheel_nodes") or []):
                lbl = str(n.get("label") if isinstance(n, dict) else n or "").strip()
                if lbl and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], lbl):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · flywheel_nodes[{i}]",
                        f"Nút vòng lặp '{lbl}' không có trong nguồn.",
                        penalty=100,
                    ))
            fw_center = str(sl.get("flywheel_center") or "").strip()
            if fw_center and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], fw_center):
                findings.append(_finding(
                    "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · flywheel_center",
                    f"Nhãn trung tâm '{fw_center}' không có trong nguồn.",
                    penalty=100,
                ))
            # Pillars
            for i, p in enumerate(sl.get("pillars") or []):
                nm = str(p.get("name") if isinstance(p, dict) else p or "").strip()
                if nm and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], nm):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · pillars[{i}]",
                        f"Trụ cột '{nm}' không có trong nguồn.",
                        penalty=100,
                    ))
            # Mermaid flowchart nodes & edges
            fc = sl.get("flowchart")
            if isinstance(fc, dict):
                fc_node_ids = {str(n.get("id")) for n in (fc.get("nodes") or []) if isinstance(n, dict)}
                for i, n in enumerate(fc.get("nodes") or []):
                    if not isinstance(n, dict):
                        continue
                    lbl = str(n.get("label") or "").strip()
                    if lbl and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], lbl):
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · flowchart.nodes[{i}]",
                            f"Nút sơ đồ '{lbl}' không có trong nguồn (nghi vấn bịa nút Mermaid).",
                            penalty=100,
                        ))
                for i, e in enumerate(fc.get("edges") or []):
                    if not isinstance(e, dict):
                        continue
                    s_id, t_id = str(e.get("source") or ""), str(e.get("target") or "")
                    if s_id not in fc_node_ids or t_id not in fc_node_ids:
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · flowchart.edges[{i}]",
                            f"Cạnh nối '{s_id}->{t_id}' tham chiếu nút không tồn tại (cấu trúc Mermaid lỗi).",
                            penalty=100,
                        ))
                    elbl = str(e.get("label") or "").strip()
                    if elbl and not dp._grounded_in_source(corpus["norm"], corpus["ascii"], elbl):
                        findings.append(_finding(
                            "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", f"{loc} · flowchart.edges[{i}].label",
                            f"Nhãn cạnh '{elbl}' không có trong nguồn.",
                            penalty=100,
                        ))
                if (fc.get("edges") or []) and not STRUCTURED_ORDER_RE.search(corpus["all_text"]):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", loc,
                        "Nguồn không có dấu hiệu thứ tự/mũi tên nhưng sơ đồ vẽ flowchart có cạnh nối (NO_INVENTED_RELATIONSHIPS).",
                        penalty=100,
                    ))

            # Mermaid IR syntax / style override audit
            msrc = sl.get("mermaid_source")
            if isinstance(msrc, str) and msrc.strip():
                mdoc = ma.parse_mermaid(msrc)
                for dd in mdoc.diagnostics:
                    if dd.severity == "ERROR":
                        findings.append(_finding(
                            "SLIDE-DIAG-03", "fact", "CRITICAL", "hard_gate", f"{loc} · mermaid_source",
                            f"Mermaid IR lỗi cú pháp ({dd.code}): {dd.message}",
                            penalty=100,
                        ))
                    elif dd.code == "MM-STYLE-OVERRIDE" and dd.severity == "WARNING":
                        findings.append(_finding(
                            "SLIDE-DIAG-04", "visual", "WARNING", "script", f"{loc} · mermaid_source",
                            f"Mermaid style bị ghi đè an toàn: {dd.message}",
                        ))

            # Relationship cues
            if (layout in {"diagram_pipeline", "ndr_stack", "corp_architecture"} or stages) and stages:
                if not STRUCTURED_ORDER_RE.search(corpus["all_text"]):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", loc,
                        "Nguồn không có dấu hiệu thứ tự tuần tự nhưng sơ đồ vẽ pipeline/mũi tên quy trình (NO_INVENTED_RELATIONSHIPS).",
                        penalty=100,
                    ))
            if (layout in {"diagram_flywheel", "ndr_flywheel"} or sl.get("flywheel_nodes")) and sl.get("flywheel_nodes"):
                if not dp.CYCLE_CUE_RE.search(corpus["all_text"]):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", loc,
                        "Nguồn không nêu quan hệ chu trình/feedback nhưng vẽ flywheel (NO_INVENTED_RELATIONSHIPS).",
                        penalty=100,
                    ))
            if (layout in {"diagram_timeline", "ndr_platform"} or milestones) and milestones:
                years = [str(m.get("year") or "") for m in milestones if isinstance(m, dict)]
                all_years = years and all(dp.YEAR_RE.fullmatch(y) for y in years)
                if not all_years and not STRUCTURED_ORDER_RE.search(corpus["all_text"]):
                    findings.append(_finding(
                        "SLIDE-FACT-15", "fact", "CRITICAL", "hard_gate", loc,
                        "Nguồn không có thứ tự thời gian rõ nhưng vẽ timeline có mũi tên nối.",
                        penalty=100,
                    ))

            # Density >6 items
            item_count = max(
                len(chart.get("labels") or []) if isinstance(chart, dict) else 0,
                len(milestones),
                len(stages),
                len(sl.get("funnel") or sl.get("tiers") or []),
                len(sl.get("flywheel_nodes") or []),
                len(sl.get("pillars") or []),
                len((sl.get("flowchart") or {}).get("nodes") or []) if isinstance(sl.get("flowchart"), dict) else 0,
            )
            if item_count > 6:
                findings.append(_finding(
                    "SLIDE-FACT-17", "density", "WARNING", "script", loc,
                    f"Sơ đồ có {item_count} mục chính (> 6) trên 1 slide — nên tách slide hoặc chuyển bảng.",
                ))

            # Citation required if diagram has numbers
            if slide_has_numbers and not str(sl.get("source_citation") or "").strip():
                # Avoid duplicate warning if chart already emitted SLIDE-FACT-13
                if not (isinstance(chart, dict) and chart.get("values")):
                    findings.append(_finding(
                        "SLIDE-FACT-13", "citation", "WARNING", "script", f"{loc} · source_citation",
                        "Sơ đồ có số liệu nhưng thiếu source_citation.",
                    ))

        # 6. UNVERIFIED / INFERRED / VERIFIED claims
        ev_state = str(sl.get("evidence_state") or (sl.get("diagram_provenance") or {}).get("evidence_state") or "").upper()
        if slide_has_numbers and not evidence_provided:
            if ev_state == "VERIFIED":
                findings.append(_finding(
                    "SLIDE-FACT-14", "fact", "CRITICAL", "hard_gate", loc,
                    "Gắn trạng thái VERIFIED khi không có evidence_dir đối chiếu (NO_SILENT_UNVERIFIED_UPGRADE).",
                    penalty=100,
                ))
            else:
                marked_unverified = (
                    ev_state == "UNVERIFIED"
                    or "unverified" in full_for_marker.lower()
                    or "chưa đối chiếu" in full_for_marker.lower()
                )
                if not marked_unverified:
                    findings.append(_finding(
                        "SLIDE-FACT-11", "citation", "WARNING", "script", loc,
                        "Thiếu evidence_dir nhưng slide số liệu chưa gắn nhãn UNVERIFIED.",
                    ))

        # Inferred items presented as confirmed
        prov = sl.get("diagram_provenance")
        if isinstance(prov, dict):
            for it in prov.get("item_states") or []:
                if isinstance(it, dict) and str(it.get("state") or "").upper() == "INFERRED":
                    marker_txt = full_for_marker.lower()
                    if "inferred" not in marker_txt and "suy luận" not in marker_txt and "~" not in visible_text:
                        findings.append(_finding(
                            "SLIDE-FACT-14", "fact", "CRITICAL", "hard_gate", loc,
                            f"Mục suy luận '{it.get('label') or it.get('name') or ''}' trình bày không gắn nhãn (inferred).",
                            penalty=100,
                        ))
        if ev_state == "INFERRED" and "inferred" not in full_for_marker.lower() and "suy luận" not in full_for_marker.lower():
            findings.append(_finding(
                "SLIDE-FACT-14", "fact", "CRITICAL", "hard_gate", loc,
                "Trạng thái INFERRED nhưng không ghi rõ (inferred) trên slide/notes.",
                penalty=100,
            ))

    # Deck-level consistency (SLIDE-FACT-12)
    for key, entries in deck_label_values.items():
        if len(entries) < 2:
            continue
        first_val = entries[0][1]
        first_unit = entries[0][2]
        for loc_ref, vnum, unit in entries[1:]:
            tol = max(1e-6, 0.0001 * max(abs(vnum), abs(first_val)))
            if abs(vnum - first_val) > tol or (first_unit and unit and first_unit != unit):
                findings.append(_finding(
                    "SLIDE-FACT-12", "fact", "WARNING", "script", loc_ref,
                    f"Giá trị '{key}' mâu thuẫn trong cùng deck: {first_val} {first_unit} ({entries[0][0]}) vs {vnum} {unit}.",
                ))

    # Plan / clarification protocol checks
    if plan is not None and has_any_diagram_slide:
        if plan.get("blocking") or any(q.get("blocking") for q in (plan.get("clarifications") or [])):
            findings.append(_finding(
                "SLIDE-DIAG-01", "fact", "CRITICAL", "hard_gate", "diagram_plan",
                "diagram_plan còn câu hỏi blocking=true nhưng slide đã chứa biểu đồ/sơ đồ (vi phạm clarification_protocol.md).",
                penalty=100,
            ))
        if plan.get("suitable_for_diagram") is False:
            findings.append(_finding(
                "SLIDE-DIAG-02", "layout", "WARNING", "script", "diagram_plan",
                "diagram_plan kết luận không phù hợp vẽ sơ đồ (suitable_for_diagram=false) nhưng slide vẫn dùng layout sơ đồ.",
            ))

    return findings


def _audit_pptx_text(pptx_path: str | Path, corpus: dict[str, Any], final: bool = False) -> list[dict[str, Any]]:
    """Audit rendered PPTX visible text against source/evidence numbers."""
    from pptx import Presentation

    findings: list[dict[str, Any]] = []
    prs = Presentation(str(pptx_path))
    evidence_provided = corpus["evidence_provided"] and not corpus["evidence_missing_path"]

    for s_idx, slide in enumerate(prs.slides, start=1):
        texts: list[str] = []
        for shape in slide.shapes:
            sname = str(getattr(shape, "name", "") or "")
            if sname.startswith("DiagramAxisTick") or sname.startswith("DiagramStepIndex"):
                continue
            if shape.has_text_frame and shape.text_frame.text.strip():
                t = shape.text_frame.text.strip()
                if re.fullmatch(r"(?:[^/]*·\s*)?\d+\s*/\s*\d+", t):
                    continue
                texts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            texts.append(cell.text.strip())
        joined = "\n".join(texts)
        loc = f"pptx slide {s_idx}"
        if PLACEHOLDER_RE.search(joined):
            sev = "CRITICAL" if final else "WARNING"
            layer = "hard_gate" if final else "script"
            findings.append(_finding(
                "SLIDE-FACT-18", "citation", sev, layer, loc,
                f"Placeholder chưa xử lý trong PPTX: {PLACEHOLDER_RE.search(joined).group(0)}",
            ))
        if FORBIDDEN_AXIS_RE.search(joined):
            findings.append(_finding(
                "SLIDE-FACT-16", "fact", "CRITICAL", "hard_gate", loc,
                "PPTX chứa trục/đơn vị cấm ('Indexed Units'/'x100').",
                penalty=100,
            ))
        # Strip placeholders before scanning numbers
        cleaned = PLACEHOLDER_RE.sub("", joined)
        # Skip footer lines containing "Nguồn:" or date stamp? keep numbers except dates in footer (dd/mm/yyyy or yyyy-mm-dd)
        cleaned = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", cleaned)
        cleaned = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b", "", cleaned)
        for n in dp._extract_all_numbers(cleaned):
            val = float(n["value"])
            token = n.get("token", "")
            unit = n.get("unit", "")
            is_pct = unit == "%" or "%" in token or "％" in token
            if is_pct:
                if not _pct_in_corpus(val, corpus):
                    findings.append(_finding(
                        "SLIDE-FACT-16", "fact", "CRITICAL", "hard_gate", loc,
                        f"PPTX chứa % '{token}' không có căn cứ trong nguồn.",
                        penalty=100,
                    ))
                continue
            if not _num_in_corpus(val, corpus):
                findings.append(_finding(
                    "SLIDE-FACT-10", "fact", "CRITICAL", "hard_gate", loc,
                    f"PPTX chứa số '{token}' không tồn tại trong input/evidence.",
                    penalty=100,
                ))
        if not evidence_provided and "unverified" not in joined.lower() and dp._extract_all_numbers(cleaned):
            findings.append(_finding(
                "SLIDE-FACT-11", "citation", "WARNING", "script", loc,
                "PPTX có số liệu nhưng thiếu nhãn UNVERIFIED khi không có evidence_dir.",
            ))
        if "verified" in joined.lower() and "unverified" not in joined.lower() and not evidence_provided:
            findings.append(_finding(
                "SLIDE-FACT-14", "fact", "CRITICAL", "hard_gate", loc,
                "PPTX gắn VERIFIED khi không có evidence_dir.",
                penalty=100,
            ))
    return findings


def run_audit(
    spec_path: str | Path | None = None,
    source_path: str | Path = "",
    evidence_path: str | Path | None = None,
    plan_path: str | Path | None = None,
    pptx_path: str | Path | None = None,
    final: bool = False,
) -> dict[str, Any]:
    corpus = _load_source_corpus(source_path, evidence_path)
    spec: dict[str, Any] | None = None
    if spec_path:
        spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    plan: dict[str, Any] | None = None
    if plan_path:
        pp = Path(plan_path)
        if not pp.is_absolute():
            pp = ROOT / pp
        if pp.exists():
            plan = json.loads(pp.read_text(encoding="utf-8"))

    findings: list[dict[str, Any]] = []
    if spec is not None:
        findings.extend(_audit_spec(spec, corpus, plan=plan, final=final))
    if pptx_path:
        findings.extend(_audit_pptx_text(pptx_path, corpus, final=final))

    hard_count = sum(1 for f in findings if f.get("severity") == "CRITICAL" or f.get("layer") == "hard_gate")
    # Audit status and the judge verdict are independent: this check supplies findings, not a judge review.
    score = compute_score(findings, target_file=pptx_path or None)
    status = "BLOCKED" if hard_count > 0 else ("PASS_WITH_WARNINGS" if findings else "PASS")

    rules = {}
    if AF_RULES_PATH.exists():
        rules = yaml.safe_load(AF_RULES_PATH.read_text(encoding="utf-8")) or {}

    return {
        "version": rules.get("version", "1.1"),
        "generated_at": _now_iso(),
        "status": status,
        "spec_path": str(spec_path) if spec_path else None,
        "pptx_path": str(pptx_path) if pptx_path else None,
        "source_path": str(source_path),
        "evidence_path": str(evidence_path) if evidence_path else None,
        "evidence_provided": corpus["evidence_provided"],
        "plan_path": str(plan_path) if plan_path else None,
        "findings_count": len(findings),
        "hard_gate_count": hard_count,
        "findings_by_rule": _group_by_rule(findings),
        "findings": findings,
        "score": score,
        "corpus_summary": {
            "numbers_found": len(corpus["values"]),
            "percent_values_found": len(corpus["percents"]),
            "evidence_files": corpus["evidence_files"],
            "evidence_facts": len(corpus["evidence_facts"]),
        },
    }


def _group_by_rule(findings: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for f in findings:
        rid = str(f.get("rule_id") or "UNKNOWN")
        counts[rid] = counts.get(rid, 0) + 1
    return counts


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Audit slide_spec/pptx against source + evidence for anti-fabrication rules.")
    parser.add_argument("--spec", default="", help="Path to slide_spec.json.")
    parser.add_argument("--pptx", default="", help="Optional path to rendered .pptx for visible-text audit.")
    parser.add_argument("--source", required=True, help="Path to source input file.")
    parser.add_argument("--evidence", default="", help="Path to evidence file/directory.")
    parser.add_argument("--plan", default="", help="Optional path to .anti-slop/diagram_plan.json.")
    parser.add_argument("--out", default=".anti-slop/anti_fab_report.json", help="Output report JSON path.")
    parser.add_argument("--findings-out", default=".anti-slop/slop_findings.json", help="Output slop_findings.json path.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 2 if any hard_gate/blocking finding exists.")
    parser.add_argument("--final", action="store_true", help="Treat unresolved placeholders as hard_gate.")
    parser.add_argument("--no-write", action="store_true", help="Do not write report files.")
    args = parser.parse_args()

    if not args.spec and not args.pptx:
        parser.error("Provide at least one of --spec or --pptx.")

    report = run_audit(
        spec_path=args.spec or None,
        source_path=args.source,
        evidence_path=args.evidence or None,
        plan_path=args.plan or None,
        pptx_path=args.pptx or None,
        final=args.final,
    )

    if not args.no_write:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = ROOT / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

        style_id = None
        mode = "GUARD"
        if args.spec:
            try:
                spec_obj = json.loads(Path(args.spec).read_text(encoding="utf-8"))
                style_id = spec_obj.get("style_id")
            except Exception:
                pass
        findings_doc = {
            "skill": "slide-slop",
            "style_id": style_id or "unknown",
            "mode": mode,
            "target": str(args.spec or args.pptx),
            "findings": report["findings"],
        }
        f_out = Path(args.findings_out)
        if not f_out.is_absolute():
            f_out = ROOT / f_out
        f_out.parent.mkdir(parents=True, exist_ok=True)
        f_out.write_text(json.dumps(findings_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "status": report["status"],
        "findings_count": report["findings_count"],
        "hard_gate_count": report["hard_gate_count"],
        "findings_by_rule": report["findings_by_rule"],
        "score": report["score"]["final_score"],
        "verdict": report["score"]["verdict"],
        "evidence_provided": report["evidence_provided"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.strict and report["hard_gate_count"] > 0:
        sys.exit(2)


if __name__ == "__main__":
    main()
