"""Offline evals for content-driven template routing and Canva bridge."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "skills" / "slide-slop" / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.route_request import route_request  # noqa: E402
import template_matcher as tm  # noqa: E402
import canva_bridge as cb  # noqa: E402

CANVA_TOOL_SCHEMA_DIR = Path.home() / ".gemini" / "antigravity" / "mcp" / "canva_canva"


def _load_json(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_template_routing_cases() -> tuple[int, int, list[str]]:
    cases = _load_json("evals/template_routing_cases.json")
    passed = 0
    failures: list[str] = []
    routed_archetypes: set[str] = set()
    routed_queries: dict[str, list[str]] = {}

    for c in cases:
        res = route_request(c["input"])
        errs: list[str] = []
        if res.get("status") != c["expected_status"]:
            errs.append(f"status={res.get('status')} expected={c['expected_status']}")
        if c.get("expected_archetype") and res.get("resolved_archetype_id") != c["expected_archetype"]:
            errs.append(f"archetype={res.get('resolved_archetype_id')} expected={c['expected_archetype']}")
        if c.get("expected_style") and res.get("resolved_style_id") != c["expected_style"]:
            errs.append(f"style={res.get('resolved_style_id')} expected={c['expected_style']}")
        if c.get("expected_resolution_source") and res.get("resolution_source") != c["expected_resolution_source"]:
            errs.append(f"resolution_source={res.get('resolution_source')} expected={c['expected_resolution_source']}")
        if c.get("expected_template_source") and res.get("resolved_template_source") != c["expected_template_source"]:
            errs.append(f"template_source={res.get('resolved_template_source')} expected={c['expected_template_source']}")
        if c.get("expected_priority_source") and res.get("priority_source") != c["expected_priority_source"]:
            errs.append(f"priority_source={res.get('priority_source')} expected={c['expected_priority_source']}")
        if c.get("expected_recommended_style") and res.get("recommended_style_id") != c["expected_recommended_style"]:
            errs.append(f"recommended_style={res.get('recommended_style_id')} expected={c['expected_recommended_style']}")
        if "expected_canva_id" in c and res.get("resolved_canva_id") != c["expected_canva_id"]:
            errs.append(f"canva_id={res.get('resolved_canva_id')} expected={c['expected_canva_id']}")
        if "expected_requires_style_confirmation" in c and res.get("requires_style_confirmation") != c["expected_requires_style_confirmation"]:
            errs.append(
                f"requires_style_confirmation={res.get('requires_style_confirmation')} expected={c['expected_requires_style_confirmation']}"
            )
        if c.get("expected_style_question"):
            qs = res.get("clarification_questions") or []
            if not any(q.get("field") == "style_id" and q.get("blocking") is True for q in qs):
                errs.append("missing blocking clarification question with field=style_id")
        if c.get("expected_query_any"):
            queries = [str(q).lower() for q in ((res.get("canva_hints") or {}).get("search_queries") or [])]
            if not any(any(term.lower() in q for q in queries) for term in c["expected_query_any"]):
                errs.append(f"queries={queries} missing any of {c['expected_query_any']}")

        if not errs:
            passed += 1
        else:
            failures.append(f"{c['id']} ({c.get('name')}): " + "; ".join(errs))

        arch = res.get("resolved_archetype_id")
        if arch:
            routed_archetypes.add(str(arch))
            routed_queries[c["id"]] = [str(q) for q in ((res.get("canva_hints") or {}).get("search_queries") or [])]

    # Core regression: distinct contents must not collapse into a single template/archetype
    if len(routed_archetypes) < 6:
        failures.append(f"Expected >=6 distinct archetypes across specific briefs, got {len(routed_archetypes)}: {sorted(routed_archetypes)}")
    else:
        passed += 1
    if "T03" in routed_queries and "T06" in routed_queries:
        if routed_queries["T03"][:2] == routed_queries["T06"][:2]:
            failures.append("T03 (pitch) and T06 (architecture) produced identical Canva search queries")
        else:
            passed += 1
    return passed, len(cases) + 2, failures


def test_canva_ranking() -> tuple[int, int, list[str]]:
    data = _load_json("evals/canva_bridge_cases.json")
    passed = 0
    failures: list[str] = []

    # 1) Finance brief should rank BT_FIN_02 top with autofill action
    prof_fin = tm.profile_content(brief="Báo cáo KPI tài chính quý 4 cho ban điều hành (board): doanh thu, biên lợi nhuận và dòng tiền", language="vi")
    sel_fin = tm.rank_canva_candidates(
        prof_fin,
        brand_templates=data["mock_brand_templates"],
        designs=data["mock_designs"],
        brand_kits=data["mock_brand_kits"],
    )
    if sel_fin["status"] == "SELECTED" and sel_fin["selected_id"] == "BT_FIN_02" and sel_fin["recommended_action"] == "autofill-design":
        passed += 1
    else:
        failures.append(f"Finance Canva ranking failed: status={sel_fin['status']} sel={sel_fin['selected_id']} action={sel_fin['recommended_action']} top={[(c['id'], c['score']) for c in sel_fin.get('candidates', [])[:3]]}")

    # 2) Pitch brief should rank BT_PITCH_01 top
    prof_pitch = tm.profile_content(brief="Pitch gọi vốn vòng Seed cho nền tảng SaaS quản lý chuỗi cung ứng, 10 slide sân khấu ít chữ tối giản", language="vi")
    sel_pitch = tm.rank_canva_candidates(
        prof_pitch,
        brand_templates=data["mock_brand_templates"],
        designs=data["mock_designs"],
        brand_kits=data["mock_brand_kits"],
    )
    if sel_pitch["status"] == "SELECTED" and sel_pitch["selected_id"] == "BT_PITCH_01":
        passed += 1
    else:
        failures.append(f"Pitch Canva ranking failed: status={sel_pitch['status']} sel={sel_pitch['selected_id']} top={[(c['id'], c['score']) for c in sel_pitch.get('candidates', [])[:3]]}")

    # 3) Architecture brief should select D_ARCH_01 (canva_design -> create-design action)
    prof_arch = tm.profile_content(brief="Báo cáo kiến trúc hệ thống microservices gồm sơ đồ thành phần, migration roadmap và rủi ro kỹ thuật", language="vi")
    sel_arch = tm.rank_canva_candidates(
        prof_arch,
        brand_templates=data["mock_brand_templates"],
        designs=data["mock_designs"],
        brand_kits=data["mock_brand_kits"],
    )
    if sel_arch["status"] == "SELECTED" and sel_arch["selected_id"] == "D_ARCH_01" and sel_arch["recommended_action"] == "create-design":
        passed += 1
    else:
        failures.append(f"Architecture Canva ranking failed: status={sel_arch['status']} sel={sel_arch['selected_id']} action={sel_arch['recommended_action']} top={[(c['id'], c['score']) for c in sel_arch.get('candidates', [])[:3]]}")

    # 4) Close candidates -> DISAMBIGUATE
    close_templates = [
        {"id": "BT_A", "title": "Startup Investor Pitch Deck", "description": "Minimal investor pitch deck for startup seed stage", "dataset": "non_empty", "fields": [{"name": "headline"}]},
        {"id": "BT_B", "title": "Startup Seed Investor Pitch Deck", "description": "Minimal investor pitch deck for startup seed stage", "dataset": "non_empty", "fields": [{"name": "headline"}]},
    ]
    sel_close = tm.rank_canva_candidates(prof_pitch, brand_templates=close_templates)
    if sel_close["status"] == "DISAMBIGUATE":
        passed += 1
    else:
        failures.append(f"Expected DISAMBIGUATE for near-tie templates, got {sel_close['status']} top={[(c['id'], c['score']) for c in sel_close.get('candidates', [])]}")

    # 5) Irrelevant template -> NO_MATCH + create-design; route_request should route to canva_ai_create
    irrelevant = [t for t in data["mock_brand_templates"] if t["id"] == "BT_IRRELEVANT"]
    sel_none = tm.rank_canva_candidates(prof_arch, brand_templates=irrelevant)
    if sel_none["status"] == "NO_MATCH" and sel_none["recommended_action"] == "create-design":
        passed += 1
    else:
        failures.append(f"Expected NO_MATCH/create-design for irrelevant template, got {sel_none['status']}/{sel_none['recommended_action']}")

    route_ai = route_request(
        {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo kiến trúc hệ thống microservices gồm sơ đồ thành phần, migration roadmap và rủi ro kỹ thuật"},
        canva_templates=irrelevant,
        canva_designs=[],
    )
    if route_ai["status"] == "ROUTED" and route_ai.get("resolved_template_source") == "canva_ai_create" and route_ai.get("recommended_action") == "create-design":
        passed += 1
    else:
        failures.append(f"route_request fallback to canva_ai_create failed: {route_ai.get('status')} src={route_ai.get('resolved_template_source')} action={route_ai.get('recommended_action')}")

    # 6) route_request with supplied canva templates selects BT_FIN_02
    route_fin = route_request(
        {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo KPI tài chính quý 4 cho ban điều hành (board): doanh thu, biên lợi nhuận và dòng tiền", "brand_kit_id": "BK_KAOPIZ"},
        canva_templates=data["mock_brand_templates"],
        canva_designs=data["mock_designs"],
        canva_brand_kits=data["mock_brand_kits"],
    )
    if route_fin["status"] == "ROUTED" and route_fin.get("resolved_canva_id") == "BT_FIN_02" and route_fin.get("recommended_action") == "autofill-design":
        passed += 1
    else:
        failures.append(f"route_request with Canva candidates failed: {route_fin.get('status')} canva_id={route_fin.get('resolved_canva_id')}")

    return passed, 7, failures


def _validate_against_canva_schema(payload: dict[str, Any], schema_file: str) -> list[str]:
    """Validate required/allowed keys against installed Canva MCP schema when available."""
    sp = CANVA_TOOL_SCHEMA_DIR / schema_file
    if not sp.exists():
        return []
    schema = json.loads(sp.read_text(encoding="utf-8"))
    errs: list[str] = []
    params = schema.get("parameters") or {}
    required = params.get("required") or []
    props = params.get("properties") or {}
    for req in required:
        if req not in payload:
            errs.append(f"missing required property '{req}' for {schema_file}")
    if params.get("additionalProperties") is False:
        extra = [k for k in payload.keys() if k not in props]
        if extra:
            errs.append(f"unexpected extra properties {extra} for {schema_file}")
    return errs


def test_canva_payload_builders() -> tuple[int, int, list[str]]:
    data = _load_json("evals/canva_bridge_cases.json")
    spec = data["sample_slide_spec"]
    passed = 0
    failures: list[str] = []

    # 1) create-design payload structure + schema validation
    prof = tm.profile_content(brief="Báo cáo KPI tài chính quý 4 cho ban điều hành", language="vi")
    res_create = cb.build_create_design_payload(spec, profile=prof, final=True)
    payload = res_create["payload"]
    errs = _validate_against_canva_schema(payload, "create-design.json")
    if res_create["errors"]:
        errs.append(f"errors={res_create['errors']}")
    if payload.get("format") != "Presentation (16:9)":
        errs.append(f"format={payload.get('format')}")
    sections = (payload.get("outline") or {}).get("sections") or []
    if len(sections) != len(spec["slides"]):
        errs.append(f"sections={len(sections)} slides={len(spec['slides'])}")
    if len(str(payload.get("user_intent") or "")) > 255:
        errs.append("user_intent exceeds 255 chars")
    if not errs:
        passed += 1
    else:
        failures.append("create-design payload: " + "; ".join(errs))

    # 2) create-design rejects unresolved placeholder in final mode
    bad_spec = json.loads(json.dumps(spec))
    bad_spec["slides"][0]["bullets"].append("[cần bổ sung: 10% thị phần]")
    res_bad = cb.build_create_design_payload(bad_spec, final=True)
    if res_bad["errors"]:
        passed += 1
    else:
        failures.append("create-design final did not block unresolved placeholder")

    # 3) autofill payload mapping + chart conversion + schema validation
    res_af = cb.build_autofill_payload(
        spec,
        dataset_schema=data["mock_template_dataset"],
        brand_template_id="BT_FIN_02",
        final=True,
        field_map={"title": "ignored_exact_map", "deck_title": "Báo cáo KPI Quý 4 - Canva", "unknown_extra_field": "x"},
    )
    af_errs = _validate_against_canva_schema(res_af["payload"], "autofill-design.json")
    if res_af["errors"]:
        af_errs.append(f"errors={res_af['errors']}")
    for must_fill in ("deck_title", "deck_subtitle", "presenter", "kpi_1_value", "kpi_1_label", "chart_1"):
        if must_fill not in res_af["filled_fields"]:
            af_errs.append(f"expected filled field '{must_fill}', got filled={res_af['filled_fields']}")
    for must_unfilled in ("hero_image", "cta"):
        if must_unfilled not in res_af["unfilled_fields"]:
            af_errs.append(f"expected unfilled field '{must_unfilled}', got unfilled={res_af['unfilled_fields']}")
    if "unknown_extra_field" not in res_af["unknown_fields"]:
        af_errs.append("unknown field_map key was not reported in unknown_fields")
    chart_val = (res_af["payload"].get("data") or {}).get("chart_1") or {}
    if chart_val.get("type") != "chart":
        af_errs.append("chart_1 missing or wrong type")
    else:
        rows = ((chart_val.get("chart_data") or {}).get("rows") or [])
        if len(rows) != 5:  # header + 4 quarters
            af_errs.append(f"chart_1 rows={len(rows)} expected 5")
        else:
            widths = {len(r.get("cells") or []) for r in rows}
            if widths != {2}:
                af_errs.append(f"chart_1 uneven cell widths {widths}")
            data_cells = [row["cells"][1] for row in rows[1:]]
            if not all(c.get("type") == "number" for c in data_cells):
                af_errs.append(f"chart_1 numeric cells invalid: {data_cells}")
    if not af_errs:
        passed += 1
    else:
        failures.append("autofill payload: " + "; ".join(af_errs))

    # 4) autofill rejects URL in image field + requires exactly one source
    res_url = cb.build_autofill_payload(
        spec,
        dataset_schema=data["mock_template_dataset"],
        brand_template_id="BT_FIN_02",
        design_id="D_FIN_999",
        field_map={"hero_image": "https://example.com/private-local.png"},
    )
    ok = (
        bool(res_url["errors"])
        and "hero_image" not in (res_url["payload"].get("data") or {})
        and any("upload-asset-from-url" in w for w in res_url["warnings"])
    )
    if ok:
        passed += 1
    else:
        failures.append(f"autofill URL/source guard failed: errors={res_url['errors']} warnings={res_url['warnings']}")

    return passed, 4, failures


def test_canva_verifier() -> tuple[int, int, list[str]]:
    data = _load_json("evals/canva_bridge_cases.json")
    spec = data["sample_slide_spec"]
    passed = 0
    failures: list[str] = []

    # 1) Clean read-design passes without hard gate
    rep_ok = cb.verify_canva_design(spec, data["mock_read_design_ok"])
    if rep_ok["status"] in {"PASS", "PASS_WITH_WARNINGS"} and "SLIDE-CANVA-01" not in rep_ok["findings_by_rule"]:
        passed += 1
    else:
        failures.append(f"Clean Canva read should pass: status={rep_ok['status']} findings={rep_ok['findings_by_rule']} details={[f['message'] for f in rep_ok['findings']]}")

    # 2) Corrupted read-design triggers SLIDE-CANVA-01..04 + BLOCKED
    rep_bad = cb.verify_canva_design(spec, data["mock_read_design_corrupted"])
    rules_hit = set(rep_bad["findings_by_rule"].keys())
    expected_rules = {"SLIDE-CANVA-01", "SLIDE-CANVA-02", "SLIDE-CANVA-03", "SLIDE-CANVA-04"}
    if rep_bad["status"] == "BLOCKED" and expected_rules.issubset(rules_hit) and rep_bad["slop_score"]["verdict"] == "BLOCKED":
        passed += 1
    else:
        failures.append(f"Corrupted read verification failed: status={rep_bad['status']} rules={sorted(rules_hit)} expected={sorted(expected_rules)} score={rep_bad['slop_score']}")

    # 3) verify CLI writes valid report + findings files
    with tempfile.TemporaryDirectory() as td:
        spec_p = Path(td) / "spec.json"
        read_p = Path(td) / "read.json"
        out_p = Path(td) / "verify.json"
        find_p = Path(td) / "findings.json"
        spec_p.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        read_p.write_text(json.dumps(data["mock_read_design_corrupted"], ensure_ascii=False), encoding="utf-8")
        import subprocess
        proc = subprocess.run(
            [
                sys.executable, str(ROOT / "skills" / "slide-slop" / "scripts" / "canva_bridge.py"),
                "verify", "--spec", str(spec_p), "--canva-read", str(read_p),
                "--out", str(out_p), "--findings-out", str(find_p),
            ],
            capture_output=True, text=True, encoding="utf-8",
        )
        ok = proc.returncode == 0 and out_p.exists() and find_p.exists()
        if ok:
            sf = json.loads(find_p.read_text(encoding="utf-8"))
            ok = sf.get("skill") == "slide-slop" and isinstance(sf.get("findings"), list) and len(sf["findings"]) >= 4
        if ok:
            passed += 1
        else:
            failures.append(f"verify CLI failed: rc={proc.returncode} stderr={proc.stderr[:300]}")

    # 4) plan_canva_sequence covers Canva autofill path and local fallback
    sel = {"status": "SELECTED", "selected_source": "canva_brand_template", "selected_id": "BT_FIN_02", "recommended_action": "autofill-design", "canva_hints": {"search_queries": ["executive kpi"], "tool_sequence": []}}
    plan_canva = cb.plan_canva_sequence(sel, has_canva_mcp=True)
    tools = [s["tool"] for s in plan_canva["steps"]]
    plan_local = cb.plan_canva_sequence(sel, has_canva_mcp=False)
    ok = (
        "get-brand-template-dataset" in tools
        and "autofill-design" in tools
        and "read-design" in tools
        and plan_local["strategy"] == "local_fallback"
        and any("pptx_adapter" in s["tool"] for s in plan_local["steps"])
    )
    if ok:
        passed += 1
    else:
        failures.append(f"plan_canva_sequence failed: tools={tools} local={plan_local.get('strategy')}")

    return passed, 4, failures


def run_all() -> tuple[int, int, list[str]]:
    total_passed = 0
    total_count = 0
    all_failures: list[str] = []
    for fn in (test_template_routing_cases, test_canva_ranking, test_canva_payload_builders, test_canva_verifier):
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
    print(f"[SLIDE_TEMPLATE] {passed}/{total} checks passed")
    if failures or passed < total:
        sys.exit(1)
    print("[PASS] All slide template routing & Canva bridge evals passed.")


if __name__ == "__main__":
    main()
