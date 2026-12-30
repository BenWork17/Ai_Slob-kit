"""Comprehensive test runner for Style Router & Input Validator with full audit log output.

Writes:
  - .anti-slop/style_router_test_log.txt    (human-readable full trace of every case)
  - .anti-slop/style_router_test_report.json (machine-readable JSON summary + per-case results)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.route_request import load_registry, route_request  # noqa: E402
from core.validate_input import validate_request, validate_request_detailed  # noqa: E402

LOG_DIR = ROOT / ".anti-slop"
LOG_TXT = LOG_DIR / "style_router_test_log.txt"
LOG_JSON = LOG_DIR / "style_router_test_report.json"


def _run_case(
    case_id: str,
    category: str,
    description: str,
    payload: Any,
    check_fn: Callable[[], tuple[bool, Any, str]],
) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        passed, actual, expectation = check_fn()
        error = None
    except Exception as exc:
        passed, actual, expectation = False, None, "No exception"
        error = f"{type(exc).__name__}: {exc}"
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
    return {
        "id": case_id,
        "category": category,
        "description": description,
        "input": payload,
        "expected": expectation,
        "actual": actual,
        "passed": passed,
        "error": error,
        "elapsed_ms": elapsed_ms,
    }


def _route_case(
    case_id: str,
    category: str,
    description: str,
    req: Any,
    expected_status: str,
    expected_style: str | None = None,
    *,
    registry: dict[str, Any] | None = None,
    extra_check: Callable[[dict[str, Any]], tuple[bool, str]] | None = None,
) -> dict[str, Any]:
    def _fn() -> tuple[bool, Any, str]:
        res = route_request(req, registry=registry)
        ok = res.get("status") == expected_status
        if expected_style is not None:
            ok = ok and res.get("resolved_style_id") == expected_style
        note = ""
        if extra_check is not None:
            extra_ok, note = extra_check(res)
            ok = ok and extra_ok
        exp = f"status={expected_status}" + (f", style={expected_style}" if expected_style else "")
        if note:
            exp += f" [{note}]"
        return ok, res, exp

    return _run_case(case_id, category, description, req, _fn)


def _validate_case(
    case_id: str,
    category: str,
    description: str,
    payload: Any,
    expected_valid: bool,
    *,
    check_paths: bool = False,
    expect_error_substr: str | None = None,
    expect_warning_substr: str | None = None,
    expect_missing: str | None = None,
) -> dict[str, Any]:
    def _fn() -> tuple[bool, Any, str]:
        res = validate_request_detailed(payload, check_paths=check_paths)
        simple_errs = validate_request(payload)
        ok = (res["valid"] == expected_valid) and (res["errors"] == simple_errs)
        parts = [f"valid={expected_valid}"]
        if expect_error_substr:
            ok = ok and any(expect_error_substr.lower() in e.lower() for e in res["errors"])
            parts.append(f"error~'{expect_error_substr}'")
        if expect_warning_substr:
            ok = ok and any(expect_warning_substr.lower() in w.lower() for w in res["warnings"])
            parts.append(f"warning~'{expect_warning_substr}'")
        if expect_missing:
            ok = ok and expect_missing in res["missing_fields"]
            parts.append(f"missing='{expect_missing}'")
        return ok, res, ", ".join(parts)

    return _run_case(case_id, category, description, payload, _fn)


def _cli_run(args: list[str], stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
        timeout=15,
    )


def build_all_results() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Existing baseline contract cases (evals/router_cases.json)
    # ------------------------------------------------------------------
    baseline = json.loads((ROOT / "evals" / "router_cases.json").read_text(encoding="utf-8"))
    for c in baseline:
        results.append(
            _route_case(
                f"BASE-{c['id']}",
                "01_baseline_contract",
                f"Baseline case {c['id']} from evals/router_cases.json",
                c["input"],
                c["expected_status"],
                c["expected_style"],
            )
        )

    # ------------------------------------------------------------------
    # 2. Input validation (core/validate_input.py)
    # ------------------------------------------------------------------
    val_cases = [
        _validate_case(
            "VAL-01", "02_validate_input", "Valid GUARD slide request with brief",
            {"mode": "GUARD", "output_type": "slide", "language": "vi", "brief": "Tạo slide báo cáo quý 4"},
            True,
        ),
        _validate_case(
            "VAL-02", "02_validate_input", "Valid GUARD slide request with target_path only",
            {"mode": "GUARD", "output_type": "slide", "target_path": "source.md"},
            True,
        ),
        _validate_case(
            "VAL-03", "02_validate_input", "Valid FIX slide request with target_path",
            {"mode": "FIX", "output_type": "slide", "output_format": "pptx", "target_path": "deck.pptx"},
            True,
        ),
        _validate_case(
            "VAL-04", "02_validate_input", "Valid request with full protected_rules",
            {
                "request_id": "req-001", "mode": "GUARD", "output_type": "slide", "output_format": "both",
                "language": "ja", "style_id": "jp-corporate", "brief": "稟議資料",
                "protected_rules": {
                    "preserve_numbers": True, "preserve_dates": True,
                    "preserve_urls_and_paths": True, "preserve_negations": True, "preserve_code_logic": True,
                },
            },
            True,
        ),
        _validate_case(
            "VAL-05", "02_validate_input", "Valid request with whitespace-trimmed brief",
            {"mode": "GUARD", "output_type": "slide", "brief": "  Nội dung hợp lệ  "},
            True,
        ),
        _validate_case(
            "VAL-06", "02_validate_input", "Missing mode",
            {"output_type": "slide", "brief": "abc"},
            False, expect_missing="mode",
        ),
        _validate_case(
            "VAL-07", "02_validate_input", "Missing output_type",
            {"mode": "GUARD", "brief": "abc"},
            False, expect_missing="output_type",
        ),
        _validate_case(
            "VAL-08", "02_validate_input", "Empty dict payload",
            {},
            False, expect_missing="mode",
        ),
        _validate_case(
            "VAL-09", "02_validate_input", "Invalid mode lowercase",
            {"mode": "guard", "output_type": "slide", "brief": "abc"},
            False, expect_error_substr="mode",
        ),
        _validate_case(
            "VAL-10", "02_validate_input", "Invalid mode enum value",
            {"mode": "DELETE", "output_type": "slide", "brief": "abc"},
            False, expect_error_substr="mode",
        ),
        _validate_case(
            "VAL-11", "02_validate_input", "Invalid output_type enum",
            {"mode": "GUARD", "output_type": "video", "brief": "abc"},
            False, expect_error_substr="output_type",
        ),
        _validate_case(
            "VAL-12", "02_validate_input", "Invalid output_format enum",
            {"mode": "GUARD", "output_type": "slide", "output_format": "pdf", "brief": "abc"},
            False, expect_error_substr="output_format",
        ),
        _validate_case(
            "VAL-13", "02_validate_input", "Invalid language enum",
            {"mode": "GUARD", "output_type": "slide", "language": "fr", "brief": "abc"},
            False, expect_error_substr="language",
        ),
        _validate_case(
            "VAL-14", "02_validate_input", "FIX missing target_path",
            {"mode": "FIX", "output_type": "slide", "brief": "sửa slide"},
            False, expect_missing="target_path",
        ),
        _validate_case(
            "VAL-15", "02_validate_input", "FIX whitespace-only target_path",
            {"mode": "FIX", "output_type": "slide", "target_path": "   \t\n  "},
            False, expect_missing="target_path",
        ),
        _validate_case(
            "VAL-16", "02_validate_input", "GUARD missing brief and target_path",
            {"mode": "GUARD", "output_type": "slide"},
            False, expect_missing="brief",
        ),
        _validate_case(
            "VAL-17", "02_validate_input", "GUARD whitespace-only brief",
            {"mode": "GUARD", "output_type": "slide", "brief": "   "},
            False, expect_missing="brief",
        ),
        _validate_case(
            "VAL-18", "02_validate_input", "Empty string style_id",
            {"mode": "GUARD", "output_type": "slide", "style_id": "   ", "brief": "abc"},
            False, expect_error_substr="style_id",
        ),
        _validate_case(
            "VAL-19", "02_validate_input", "Non-dict payload None",
            None, False, expect_error_substr="JSON object",
        ),
        _validate_case(
            "VAL-20", "02_validate_input", "Non-dict payload list",
            [{"mode": "GUARD"}], False, expect_error_substr="JSON object",
        ),
        _validate_case(
            "VAL-21", "02_validate_input", "Non-dict payload string",
            "GUARD slide", False, expect_error_substr="JSON object",
        ),
        _validate_case(
            "VAL-22", "02_validate_input", "Wrong type for brief (int)",
            {"mode": "GUARD", "output_type": "slide", "brief": 12345},
            False, expect_error_substr="brief",
        ),
        _validate_case(
            "VAL-23", "02_validate_input", "Wrong type in protected_rules",
            {"mode": "GUARD", "output_type": "slide", "brief": "abc", "protected_rules": {"preserve_numbers": "yes"}},
            False, expect_error_substr="preserve_numbers",
        ),
        _validate_case(
            "VAL-24", "02_validate_input", "Warning on output_type=auto",
            {"mode": "GUARD", "output_type": "auto", "brief": "abc"},
            True, expect_warning_substr="output_type",
        ),
        _validate_case(
            "VAL-25", "02_validate_input", "Warning on language=multi",
            {"mode": "GUARD", "output_type": "slide", "language": "multi", "brief": "abc"},
            True, expect_warning_substr="multi",
        ),
        _validate_case(
            "VAL-26", "02_validate_input", "Warning on disabled protected_rules",
            {"mode": "GUARD", "output_type": "slide", "brief": "abc", "protected_rules": {"preserve_numbers": False}},
            True, expect_warning_substr="preserve_numbers",
        ),
        _validate_case(
            "VAL-27", "02_validate_input", "Warning on slide output_format mismatch",
            {"mode": "GUARD", "output_type": "slide", "output_format": "txt", "brief": "abc"},
            True, expect_warning_substr="output_format",
        ),
        _validate_case(
            "VAL-28", "02_validate_input", "Warning on slide FIX target extension mismatch",
            {"mode": "FIX", "output_type": "slide", "target_path": "notes.md"},
            True, expect_warning_substr="phần mở rộng",
        ),
        _validate_case(
            "VAL-29", "02_validate_input", "Warning on missing path with check_paths=True",
            {"mode": "FIX", "output_type": "slide", "target_path": "no_such_deck_999.pptx"},
            True, check_paths=True, expect_warning_substr="không tìm thấy",
        ),
        _validate_case(
            "VAL-30", "02_validate_input", "Warning on blank evidence_dir",
            {"mode": "GUARD", "output_type": "slide", "brief": "abc", "evidence_dir": "   "},
            True, expect_warning_substr="evidence_dir",
        ),
    ]
    results.extend(val_cases)

    # ------------------------------------------------------------------
    # 3. Positive routing: jp-corporate
    # ------------------------------------------------------------------
    jp_cases = [
        ("JP-01", "Japanese お客様 + 稟議", {"output_type": "slide", "language": "ja", "style_hint": "お客様向け 稟議資料"}),
        ("JP-02", "Ho-Ren-So hyphenated (vi)", {"output_type": "slide", "language": "vi", "style_hint": "báo cáo ho-ren-so"}),
        ("JP-03", "Ho Ren So spaced (vi)", {"output_type": "slide", "language": "vi", "style_hint": "báo cáo ho ren so"}),
        ("JP-04", "Horenso single word (ja)", {"output_type": "slide", "language": "ja", "style_hint": "horenso 進捗報告"}),
        ("JP-05", "Outsource + SIer (vi)", {"output_type": "slide", "language": "vi", "style_hint": "slide dự án outsource cho SIer"}),
        ("JP-06", "Ringi via audience field", {"output_type": "slide", "language": "vi", "style_hint": "", "audience": "ban phê duyệt ringi"}),
        ("JP-07", "Phụ lục + rủi ro via brief", {"output_type": "slide", "language": "vi", "style_hint": "", "brief": "Trình bày rủi ro và phụ lục chi tiết"}),
        ("JP-08", "Japan EN with 3 triggers", {"output_type": "slide", "language": "en", "style_hint": "Japan SIer outsource ringi deck"}),
        ("JP-09", "Japanese no-space compound お客様稟議", {"output_type": "slide", "language": "ja", "style_hint": "お客様稟議"}),
        ("JP-10", "Keyword Nhật Bản (vi)", {"output_type": "slide", "language": "vi", "style_hint": "proposal gửi công ty Nhật Bản"}),
    ]
    for cid, desc, req in jp_cases:
        results.append(_route_case(cid, "03_positive_jp_corporate", desc, req, "ROUTED", "jp-corporate"))

    # ------------------------------------------------------------------
    # 4. Positive routing: academic-defense
    # ------------------------------------------------------------------
    acad_cases = [
        ("AC-01", "Đồ án tốt nghiệp", {"output_type": "slide", "language": "vi", "style_hint": "slide bảo vệ đồ án tốt nghiệp"}),
        ("AC-02", "Khóa luận", {"output_type": "slide", "language": "vi", "style_hint": "khóa luận ngành CNTT"}),
        ("AC-03", "LaTeX + công thức", {"output_type": "slide", "language": "vi", "style_hint": "trình bày công thức LaTeX"}),
        ("AC-04", "Thực nghiệm", {"output_type": "slide", "language": "vi", "style_hint": "báo cáo kết quả thực nghiệm"}),
        ("AC-05", "Beamer + paper (en)", {"output_type": "slide", "language": "en", "style_hint": "Beamer slides for research paper"}),
        ("AC-06", "Seminar (en)", {"output_type": "slide", "language": "en", "style_hint": "weekly lab seminar"}),
        ("AC-07", "Hội nghị học thuật", {"output_type": "slide", "language": "vi", "style_hint": "bài trình bày hội nghị học thuật"}),
        ("AC-08", "Academic audience only", {"output_type": "slide", "language": "en", "style_hint": "", "audience": "academic committee"}),
        ("AC-09", "Bảo vệ via brief only", {"output_type": "slide", "language": "vi", "style_hint": "", "brief": "Chuẩn bị bài bảo vệ trước hội đồng"}),
    ]
    for cid, desc, req in acad_cases:
        results.append(_route_case(cid, "04_positive_academic_defense", desc, req, "ROUTED", "academic-defense"))

    # ------------------------------------------------------------------
    # 5. Positive routing: western-keynote
    # ------------------------------------------------------------------
    wk_cases = [
        ("WK-01", "Apple keynote (en)", {"output_type": "slide", "language": "en", "style_hint": "Apple keynote launch"}),
        ("WK-02", "Pitch gọi vốn (vi)", {"output_type": "slide", "language": "vi", "style_hint": "pitch gọi vốn seed round"}),
        ("WK-03", "TED talk", {"output_type": "slide", "language": "en", "style_hint": "TED talk deck"}),
        ("WK-04", "10/20/30 rule", {"output_type": "slide", "language": "en", "style_hint": "follow 10/20/30 rule"}),
        ("WK-05", "10-20-30 hyphen variant", {"output_type": "slide", "language": "en", "style_hint": "follow 10-20-30 style"}),
        ("WK-06", "Ra mắt sản phẩm + sân khấu", {"output_type": "slide", "language": "vi", "style_hint": "ra mắt sản phẩm trên sân khấu"}),
        ("WK-07", "Zen minimal (en)", {"output_type": "slide", "language": "en", "style_hint": "zen minimal presentation"}),
        ("WK-08", "Tối giản ít chữ (vi)", {"output_type": "slide", "language": "vi", "style_hint": "slide tối giản, ít chữ"}),
        ("WK-09", "Keynote via brief", {"output_type": "slide", "language": "en", "style_hint": "", "brief": "Stage keynote for product reveal"}),
    ]
    for cid, desc, req in wk_cases:
        results.append(_route_case(cid, "05_positive_western_keynote", desc, req, "ROUTED", "western-keynote"))

    # ------------------------------------------------------------------
    # 6. Positive routing: standard-clean
    # ------------------------------------------------------------------
    sc_cases = [
        ("SC-01", "Mặc định (vi)", {"output_type": "slide", "language": "vi", "style_hint": "dùng mẫu mặc định"}),
        ("SC-02", "Bản chuẩn (vi)", {"output_type": "slide", "language": "vi", "style_hint": "tạo slide bản chuẩn gọn gàng"}),
        ("SC-03", "Cơ bản (vi)", {"output_type": "slide", "language": "vi", "style_hint": "slide cơ bản cho nhóm nội bộ"}),
        ("SC-04", "Default (en)", {"output_type": "slide", "language": "en", "style_hint": "use default slide layout"}),
        ("SC-05", "Standard (en)", {"output_type": "slide", "language": "en", "style_hint": "standard clean deck"}),
    ]
    for cid, desc, req in sc_cases:
        results.append(_route_case(cid, "06_positive_standard_clean", desc, req, "ROUTED", "standard-clean"))

    # ------------------------------------------------------------------
    # 7. Explicit style_id, typos, backlog, empty
    # ------------------------------------------------------------------
    results.extend([
        _route_case("EX-01", "07_explicit_style_id", "Explicit jp-corporate", {"output_type": "slide", "style_id": "jp-corporate"}, "ROUTED", "jp-corporate", extra_check=lambda r: (r["confidence"] == 1.0, "confidence=1.0")),
        _route_case("EX-02", "07_explicit_style_id", "Explicit academic-defense", {"output_type": "slide", "style_id": "academic-defense"}, "ROUTED", "academic-defense"),
        _route_case("EX-03", "07_explicit_style_id", "Explicit western-keynote", {"output_type": "slide", "style_id": "western-keynote"}, "ROUTED", "western-keynote"),
        _route_case("EX-04", "07_explicit_style_id", "Explicit standard-clean", {"output_type": "slide", "style_id": "standard-clean"}, "ROUTED", "standard-clean"),
        _route_case("EX-05", "07_explicit_style_id", "Explicit uppercase with spaces", {"output_type": "slide", "style_id": "  Western-Keynote  "}, "ROUTED", "western-keynote"),
        _route_case("EX-06", "07_explicit_style_id", "Explicit AUTO triggers auto-routing", {"output_type": "slide", "style_id": " AUTO ", "language": "en", "style_hint": "Apple keynote"}, "ROUTED", "western-keynote"),
        _route_case("EX-07", "07_explicit_style_id", "Backlog consulting-mbb returns NEEDS_INPUT", {"output_type": "slide", "style_id": "consulting-mbb"}, "NEEDS_INPUT", extra_check=lambda r: ("backlog" in r.get("reason", "").lower(), "mentions backlog")),
        _route_case("EX-08", "07_explicit_style_id", "Underscore typo western_keynote suggests hyphenated", {"output_type": "slide", "style_id": "western_keynote"}, "NEEDS_INPUT", extra_check=lambda r: ("western-keynote" in r.get("did_you_mean", []), "did_you_mean")),
        _route_case("EX-09", "07_explicit_style_id", "Typo jp-coporate suggests jp-corporate", {"output_type": "slide", "style_id": "jp-coporate"}, "NEEDS_INPUT", extra_check=lambda r: ("jp-corporate" in r.get("did_you_mean", []), "did_you_mean")),
        _route_case("EX-10", "07_explicit_style_id", "Unknown nonexistent style_id", {"output_type": "slide", "style_id": "cyber-neon-9000"}, "NEEDS_INPUT"),
        _route_case("EX-11", "07_explicit_style_id", "Empty string style_id", {"output_type": "slide", "style_id": ""}, "NEEDS_INPUT"),
        _route_case("EX-12", "07_explicit_style_id", "Whitespace style_id", {"output_type": "slide", "style_id": "   "}, "NEEDS_INPUT"),
    ])

    # ------------------------------------------------------------------
    # 8. Word-boundary & Vietnamese homonym false-positive protection
    # ------------------------------------------------------------------
    fp_cases = [
        ("FP-01", "ted inside 'updated'", {"output_type": "slide", "language": "en", "style_hint": "updated slides for Friday meeting"}, "DISAMBIGUATE", None),
        ("FP-02", "ted inside 'created'", {"output_type": "slide", "language": "en", "style_hint": "created presentation for team sync"}, "DISAMBIGUATE", None),
        ("FP-03", "ted inside 'presented expected detailed'", {"output_type": "slide", "language": "en", "style_hint": "presented expected detailed results"}, "DISAMBIGUATE", None),
        ("FP-04", "ted inside 'completed requested'", {"output_type": "slide", "language": "en", "style_hint": "completed requested project plan"}, "DISAMBIGUATE", None),
        ("FP-05", "jp inside 'jpg' and 'jpeg'", {"output_type": "slide", "language": "en", "style_hint": "export slide logo as jpg and jpeg"}, "DISAMBIGUATE", None),
        ("FP-06", "zen inside 'dozen frozen citizen'", {"output_type": "slide", "language": "en", "style_hint": "dozen frozen citizen examples"}, "DISAMBIGUATE", None),
        ("FP-07", "apple/paper inside 'pineapple wallpaper newspaper'", {"output_type": "slide", "language": "en", "style_hint": "pineapple juice wallpaper newspaper"}, "DISAMBIGUATE", None),
        ("FP-08", "nhật inside 'cập nhật'", {"output_type": "slide", "language": "vi", "style_hint": "cập nhật slide báo cáo tuần"}, "DISAMBIGUATE", None),
        ("FP-09", "nhật inside 'chủ nhật'", {"output_type": "slide", "language": "vi", "style_hint": "slide thuyết trình ngày chủ nhật"}, "DISAMBIGUATE", None),
        ("FP-10", "nhật inside 'sinh nhật' and 'nhật ký'", {"output_type": "slide", "language": "vi", "style_hint": "sinh nhật công ty và nhật ký dự án"}, "DISAMBIGUATE", None),
        ("FP-11", "chuẩn inside 'chuẩn bị'", {"output_type": "slide", "language": "vi", "style_hint": "chuẩn bị slide họp đầu tuần"}, "DISAMBIGUATE", None),
        ("FP-12", "chuẩn inside 'chuẩn đoán'", {"output_type": "slide", "language": "vi", "style_hint": "chuẩn đoán lỗi hệ thống"}, "DISAMBIGUATE", None),
        ("FP-13", "cập nhật ignored but real Nhật matched", {"output_type": "slide", "language": "vi", "style_hint": "cập nhật slide cho khách hàng Nhật"}, "ROUTED", "jp-corporate"),
        ("FP-14", "chuẩn bị ignored but bảo vệ đồ án matched", {"output_type": "slide", "language": "vi", "style_hint": "chuẩn bị slide bảo vệ đồ án"}, "ROUTED", "academic-defense"),
        ("FP-15", "updated ignored but Apple keynote pitch matched", {"output_type": "slide", "language": "en", "style_hint": "updated Apple keynote pitch"}, "ROUTED", "western-keynote"),
        ("FP-16", "updated must NOT hit jp anti-trigger ted", {"output_type": "slide", "language": "vi", "style_hint": "slide khách hàng Nhật có updated data"}, "ROUTED", "jp-corporate"),
        ("FP-17", "chuẩn bị ignored but Apple keynote matched", {"output_type": "slide", "language": "vi", "style_hint": "chuẩn bị slide Apple keynote"}, "ROUTED", "western-keynote"),
        ("FP-18", "pitch inside 'pitcher' and 'pitched'", {"output_type": "slide", "language": "en", "style_hint": "baseball pitcher pitched fastball"}, "DISAMBIGUATE", None),
    ]
    for cid, desc, req, st, sty in fp_cases:
        results.append(_route_case(cid, "08_false_positive_protection", desc, req, st, sty))

    # ------------------------------------------------------------------
    # 9. Negation & anti-trigger handling
    # ------------------------------------------------------------------
    neg_cases = [
        ("NG-01", "VI negate keynote, route Nhật", {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote, làm cho khách hàng Nhật"}, "ROUTED", "jp-corporate"),
        ("NG-02", "EN negate academic, route keynote", {"output_type": "slide", "language": "en", "style_hint": "not academic defense, Apple keynote pitch"}, "ROUTED", "western-keynote"),
        ("NG-03", "EN avoid ringi, route TED pitch", {"output_type": "slide", "language": "en", "style_hint": "avoid ringi, minimal TED pitch"}, "ROUTED", "western-keynote"),
        ("NG-04", "JA negate Ringi with ではなく", {"output_type": "slide", "language": "en", "style_hint": "Ringiではなく、Apple keynote"}, "ROUTED", "western-keynote"),
        ("NG-05", "VI negated anti-trigger 'không dùng bảng dày'", {"output_type": "slide", "language": "vi", "style_hint": "làm slide tối giản, không dùng bảng dày"}, "ROUTED", "western-keynote"),
        ("NG-06", "EN negated anti-triggers 'no ringi, no read-deck'", {"output_type": "slide", "language": "en", "style_hint": "minimal keynote, no ringi, no read-deck"}, "ROUTED", "western-keynote"),
        ("NG-07", "Only negated keynote -> DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote"}, "DISAMBIGUATE", None),
        ("NG-08", "Only negated học thuật -> DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "đừng làm theo phong cách học thuật"}, "DISAMBIGUATE", None),
        ("NG-09", "Only negated EN jp & academic -> DISAMBIGUATE", {"output_type": "slide", "language": "en", "style_hint": "not jp, not academic"}, "DISAMBIGUATE", None),
        ("NG-10", "VI tránh dùng kiểu nhật -> DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "tránh dùng kiểu nhật"}, "DISAMBIGUATE", None),
        ("NG-11", "VI Nhật with tránh TED", {"output_type": "slide", "language": "vi", "style_hint": "làm slide khách hàng Nhật, tránh phong cách TED"}, "ROUTED", "jp-corporate"),
        ("NG-12", "Registry anti-trigger: khóa luận gọi vốn", {"output_type": "slide", "language": "vi", "style_hint": "khóa luận gọi vốn"}, "ROUTED", "western-keynote"),
        ("NG-13", "VI negated 'không làm kiểu keynote mà làm kiểu Nhật'", {"output_type": "slide", "language": "vi", "style_hint": "không làm kiểu keynote mà làm kiểu Nhật"}, "ROUTED", "jp-corporate"),
        ("NG-14", "EN 'do not follow academic style, instead pitch'", {"output_type": "slide", "language": "en", "style_hint": "do not follow academic style, instead pitch"}, "ROUTED", "western-keynote"),
    ]
    for cid, desc, req, st, sty in neg_cases:
        results.append(_route_case(cid, "09_negation_and_anti_triggers", desc, req, st, sty))

    # ------------------------------------------------------------------
    # 10. Ambiguous, conflicting ties, and generic prompts
    # ------------------------------------------------------------------
    amb_cases = [
        ("AM-01", "Empty hint (vi)", {"output_type": "slide", "language": "vi", "style_hint": ""}),
        ("AM-02", "Empty hint (en)", {"output_type": "slide", "language": "en", "style_hint": ""}),
        ("AM-03", "Empty hint (ja)", {"output_type": "slide", "language": "ja", "style_hint": ""}),
        ("AM-04", "Whitespace-only hint", {"output_type": "slide", "language": "vi", "style_hint": "   \n\t  "}),
        ("AM-05", "Generic VI request", {"output_type": "slide", "language": "vi", "style_hint": "làm giúp slide"}),
        ("AM-06", "Generic EN request", {"output_type": "slide", "language": "en", "style_hint": "review my deck"}),
        ("AM-07", "Generic JA request", {"output_type": "slide", "language": "ja", "style_hint": "スライドを作成"}),
        ("AM-08", "Generic Q4 deck", {"output_type": "slide", "language": "vi", "style_hint": "tạo bài thuyết trình quý 4"}),
        ("AM-09", "Tie: gọi vốn kiểu Nhật", {"output_type": "slide", "language": "vi", "style_hint": "làm slide gọi vốn kiểu Nhật"}),
        ("AM-10", "Tie: đồ án kiểu Apple keynote", {"output_type": "slide", "language": "vi", "style_hint": "làm slide đồ án kiểu Apple keynote"}),
        ("AM-11", "Tie: chuẩn học thuật", {"output_type": "slide", "language": "vi", "style_hint": "làm slide chuẩn học thuật"}),
        ("AM-12", "Tie: chuẩn doanh nghiệp Nhật", {"output_type": "slide", "language": "vi", "style_hint": "làm slide chuẩn doanh nghiệp Nhật"}),
        ("AM-13", "Tie: bảo vệ đồ án với bảng dày ringi", {"output_type": "slide", "language": "vi", "style_hint": "bảo vệ đồ án với bảng dày kiểu ringi"}),
        ("AM-14", "Tie: mặc định hay tối giản", {"output_type": "slide", "language": "vi", "style_hint": "nên làm mặc định hay tối giản"}),
    ]
    for cid, desc, req in amb_cases:
        results.append(_route_case(cid, "10_ambiguous_and_ties", desc, req, "DISAMBIGUATE", None))

    # ------------------------------------------------------------------
    # 11. Unicode, multi-language, malformed & edge inputs
    # ------------------------------------------------------------------
    nfd_hint = unicodedata.normalize("NFD", "bảo vệ đồ án có công thức")
    fw_hint = "Ａｐｐｌｅ Ｋｅｙｎｏｔｅ １０／２０／３０"
    long_brief = ("Tổng quan dự án và kế hoạch quý tới. " * 150) + "Cuối cùng dùng phong cách Beamer LaTeX."

    edge_cases = [
        ("ED-01", "Vietnamese NFD decomposed accents", {"output_type": "slide", "language": "vi", "style_hint": nfd_hint}, "ROUTED", "academic-defense"),
        ("ED-02", "Japanese full-width ASCII keynote 10/20/30", {"output_type": "slide", "language": "en", "style_hint": fw_hint}, "ROUTED", "western-keynote"),
        ("ED-03", "Japanese full-width ＪＰ お客様", {"output_type": "slide", "language": "ja", "style_hint": "ＪＰ お客様"}, "ROUTED", "jp-corporate"),
        ("ED-04", "language=multi with keynote pitch", {"output_type": "slide", "language": "multi", "style_hint": "Apple keynote pitch"}, "ROUTED", "western-keynote"),
        ("ED-05", "language=multi with 稟議", {"output_type": "slide", "language": "multi", "style_hint": "稟議"}, "ROUTED", "jp-corporate"),
        ("ED-06", "language=multi with khóa luận", {"output_type": "slide", "language": "multi", "style_hint": "khóa luận"}, "ROUTED", "academic-defense"),
        ("ED-07", "language=multi with empty hint", {"output_type": "slide", "language": "multi", "style_hint": ""}, "DISAMBIGUATE", None),
        ("ED-08", "language=ja with 3 EN triggers -> western-keynote", {"output_type": "slide", "language": "ja", "style_hint": "Apple keynote pitch"}, "ROUTED", "western-keynote"),
        ("ED-09", "language=vi with Japanese 稟議資料", {"output_type": "slide", "language": "vi", "style_hint": "稟議資料"}, "ROUTED", "jp-corporate"),
        ("ED-10", "Uppercase & punctuation whitespace noise", {"output_type": "slide", "language": "en", "style_hint": "  \n\tAPPLE,\n  KEYNOTE! (pitch)  "}, "ROUTED", "western-keynote"),
        ("ED-11", "None values in text fields", {"output_type": "slide", "language": "vi", "style_hint": None, "audience": None, "brief": None}, "DISAMBIGUATE", None),
        ("ED-12", "Non-string style_hint (int)", {"output_type": "slide", "language": "vi", "style_hint": 999}, "DISAMBIGUATE", None),
        ("ED-13", "Long brief (>5000 chars) with trigger at end", {"output_type": "slide", "language": "vi", "brief": long_brief}, "ROUTED", "academic-defense"),
        ("ED-14", "Omitted output_type/mode/language defaults cleanly", {"style_hint": "Apple keynote"}, "ROUTED", "western-keynote"),
        ("ED-15", "Non-dict request None", None, "NEEDS_INPUT", None),
        ("ED-16", "Non-dict request list", ["slide"], "NEEDS_INPUT", None),
        ("ED-17", "Unsupported output_type=report", {"output_type": "report", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-18", "Unsupported output_type=text", {"output_type": "text", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-19", "Unsupported output_type=code", {"output_type": "code", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-20", "Unsupported output_type=frontend", {"output_type": "frontend", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-21", "output_type=auto returns NEEDS_INPUT", {"output_type": "auto", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-22", "Empty output_type returns NEEDS_INPUT", {"output_type": "", "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-23", "None output_type returns NEEDS_INPUT", {"output_type": None, "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("ED-24", "Invalid mode DELETE returns NEEDS_INPUT", {"output_type": "slide", "mode": "DELETE"}, "NEEDS_INPUT", None),
        ("ED-25", "Lowercase mode guard returns NEEDS_INPUT", {"output_type": "slide", "mode": "guard"}, "NEEDS_INPUT", None),
    ]
    for cid, desc, req, st, sty in edge_cases:
        results.append(_route_case(cid, "11_unicode_edge_malformed", desc, req, st, sty))

    # Determinism check
    def _det_check() -> tuple[bool, Any, str]:
        req = {"output_type": "slide", "mode": "GUARD", "language": "vi", "style_hint": "đồ án bảo vệ công thức LaTeX"}
        r1 = route_request(req)
        r2 = route_request(req)
        return r1 == r2, {"equal": r1 == r2, "style": r1.get("resolved_style_id")}, "identical outputs across runs"

    results.append(_run_case("ED-26", "11_unicode_edge_malformed", "Determinism across repeated calls", "same request x2", _det_check))

    # Custom registry override check (future report output readiness)
    custom_reg = {
        "version": "test",
        "confidence_threshold": 0.70,
        "min_margin": 0.15,
        "styles": {
            "report": {
                "fallback": "standard-report",
                "packs": {
                    "standard-report": {
                        "languages": ["vi", "en"],
                        "triggers": ["standard", "mặc định"],
                        "anti_triggers": [],
                        "skill": "skills/report-slop/SKILL.md",
                        "style_file": "skills/report-slop/styles/standard-report.yaml",
                        "description": "Fallback report",
                    },
                    "jp-horensou": {
                        "languages": ["ja", "vi"],
                        "triggers": ["horensou", "ho-ren-so", "報連相"],
                        "anti_triggers": [],
                        "skill": "skills/report-slop/SKILL.md",
                        "style_file": "skills/report-slop/styles/jp-horensou.yaml",
                        "description": "Ho-Ren-So report",
                    },
                },
            }
        },
    }
    results.append(
        _route_case(
            "ED-27", "11_unicode_edge_malformed", "Custom registry routes future report output",
            {"output_type": "report", "language": "ja", "style_hint": "報連相レポート"},
            "ROUTED", "jp-horensou", registry=custom_reg,
        )
    )

    # ------------------------------------------------------------------
    # 12. CLI end-to-end tests
    # ------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        valid_req_file = tmp_dir / "valid_req.json"
        valid_req_file.write_text(
            json.dumps({
                "mode": "GUARD", "output_type": "slide", "language": "vi",
                "style_hint": "bảo vệ đồ án có công thức LaTeX", "brief": "Tạo slide khóa luận",
            }, ensure_ascii=False),
            encoding="utf-8",
        )
        invalid_req_file = tmp_dir / "invalid_req.json"
        invalid_req_file.write_text(
            json.dumps({"mode": "FIX", "output_type": "slide", "brief": "sửa slide"}, ensure_ascii=False),
            encoding="utf-8",
        )
        bad_json_file = tmp_dir / "bad.json"
        bad_json_file.write_text("{not valid json", encoding="utf-8")
        out_val = tmp_dir / "val_out.json"
        out_plan = tmp_dir / "routing_plan.json"

        def _cli_check(
            args: list[str], exp_rc: int, check_json: Callable[[dict[str, Any]], bool], exp_desc: str, stdin_text: str | None = None
        ) -> tuple[bool, Any, str]:
            proc = _cli_run(args, stdin_text=stdin_text)
            parsed = json.loads(proc.stdout) if proc.stdout.strip() else {}
            ok = (proc.returncode == exp_rc) and check_json(parsed)
            return ok, {"rc": proc.returncode, "stdout": parsed, "stderr": proc.stderr.strip()}, exp_desc

        results.extend([
            _run_case(
                "CLI-01", "12_cli_e2e", "validate_input.py --input valid JSON",
                str(valid_req_file),
                lambda: _cli_check(["core/validate_input.py", "--input", str(valid_req_file), "--out", str(out_val)], 0, lambda d: d["valid"] is True and out_val.exists(), "rc=0, valid=True, out written"),
            ),
            _run_case(
                "CLI-02", "12_cli_e2e", "validate_input.py --stdin valid JSON",
                "stdin GUARD slide",
                lambda: _cli_check(["core/validate_input.py", "--stdin"], 0, lambda d: d["valid"] is True, "rc=0, valid=True", stdin_text=json.dumps({"mode": "GUARD", "output_type": "slide", "brief": "ok"})),
            ),
            _run_case(
                "CLI-03", "12_cli_e2e", "validate_input.py --input invalid FIX missing target",
                str(invalid_req_file),
                lambda: _cli_check(["core/validate_input.py", "--input", str(invalid_req_file)], 1, lambda d: d["valid"] is False and "target_path" in d["missing_fields"], "rc=1, valid=False, missing target_path"),
            ),
            _run_case(
                "CLI-04", "12_cli_e2e", "validate_input.py invalid JSON file",
                str(bad_json_file),
                lambda: _cli_check(["core/validate_input.py", "--input", str(bad_json_file)], 1, lambda d: d["valid"] is False, "rc=1, valid=False"),
            ),
            _run_case(
                "CLI-05", "12_cli_e2e", "validate_input.py inline flags + --check-paths warning",
                "--mode FIX --output slide --target nope.pptx --check-paths",
                lambda: _cli_check(["core/validate_input.py", "--mode", "FIX", "--output", "slide", "--target", "nope.pptx", "--check-paths"], 0, lambda d: d["valid"] is True and any("không tìm thấy" in w.lower() for w in d["warnings"]), "rc=0, valid=True, missing-path warning"),
            ),
            _run_case(
                "CLI-06", "12_cli_e2e", "route_request.py inline flags ROUTED",
                "--output slide --mode GUARD --lang en --hint 'Apple keynote pitch'",
                lambda: _cli_check(["core/route_request.py", "--output", "slide", "--mode", "GUARD", "--lang", "en", "--hint", "Apple keynote pitch"], 0, lambda d: d["status"] == "ROUTED" and d["resolved_style_id"] == "western-keynote", "rc=0, ROUTED western-keynote"),
            ),
            _run_case(
                "CLI-07", "12_cli_e2e", "route_request.py inline flags DISAMBIGUATE",
                "--output slide --mode GUARD --lang vi --hint 'cập nhật slide báo cáo'",
                lambda: _cli_check(["core/route_request.py", "--output", "slide", "--mode", "GUARD", "--lang", "vi", "--hint", "cập nhật slide báo cáo"], 0, lambda d: d["status"] == "DISAMBIGUATE" and "cập nhật" in d.get("ignored_phrases", []), "rc=0, DISAMBIGUATE, ignored cập nhật"),
            ),
            _run_case(
                "CLI-08", "12_cli_e2e", "route_request.py --input --validate --out",
                str(valid_req_file),
                lambda: _cli_check(["core/route_request.py", "--input", str(valid_req_file), "--validate", "--out", str(out_plan)], 0, lambda d: d["status"] == "ROUTED" and d["resolved_style_id"] == "academic-defense" and out_plan.exists(), "rc=0, ROUTED academic-defense, out written"),
            ),
            _run_case(
                "CLI-09", "12_cli_e2e", "route_request.py --input invalid --validate exits 1",
                str(invalid_req_file),
                lambda: _cli_check(["core/route_request.py", "--input", str(invalid_req_file), "--validate"], 1, lambda d: d["status"] == "NEEDS_INPUT" and "input_errors" in d, "rc=1, NEEDS_INPUT with input_errors"),
            ),
            _run_case(
                "CLI-10", "12_cli_e2e", "route_request.py --style consulting-mbb",
                "--output slide --style consulting-mbb",
                lambda: _cli_check(["core/route_request.py", "--output", "slide", "--style", "consulting-mbb"], 0, lambda d: d["status"] == "NEEDS_INPUT", "rc=0, NEEDS_INPUT backlog"),
            ),
            _run_case(
                "CLI-11", "12_cli_e2e", "route_request.py bad JSON file exits 1",
                str(bad_json_file),
                lambda: _cli_check(["core/route_request.py", "--input", str(bad_json_file)], 1, lambda d: d["status"] == "NEEDS_INPUT", "rc=1, NEEDS_INPUT bad JSON"),
            ),
            _run_case(
                "CLI-12", "12_cli_e2e", "route_request.py --brief carries trigger",
                "--output slide --brief 'pitch gọi vốn sân khấu'",
                lambda: _cli_check(["core/route_request.py", "--output", "slide", "--brief", "pitch gọi vốn sân khấu"], 0, lambda d: d["status"] == "ROUTED" and d["resolved_style_id"] == "western-keynote", "rc=0, ROUTED western-keynote"),
            ),
        ])

    # ------------------------------------------------------------------
    # 13. Extra real-world Vietnamese/EN/JA & CLI edge cases
    # ------------------------------------------------------------------
    extra_cases = [
        ("EXA-01", "VI uppercase diacritics BẢO VỆ ĐỒ ÁN", {"output_type": "slide", "language": "vi", "style_hint": "BẢO VỆ ĐỒ ÁN TỐT NGHIỆP"}, "ROUTED", "academic-defense"),
        ("EXA-02", "VI uppercase diacritics TỐI GIẢN ÍT CHỮ", {"output_type": "slide", "language": "vi", "style_hint": "SLIDE TỐI GIẢN ÍT CHỮ"}, "ROUTED", "western-keynote"),
        ("EXA-03", "VI compound negation: không dùng keynote hay học thuật", {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote hay học thuật"}, "DISAMBIGUATE", None),
        ("EXA-04", "VI negated keynote then positive bảo vệ đồ án", {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote, muốn làm slide bảo vệ đồ án"}, "ROUTED", "academic-defense"),
        ("EXA-05", "VI Japanese language but explicitly no ringi -> DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "slide tiếng nhật nhưng không dùng ringi"}, "DISAMBIGUATE", None),
        ("EXA-06", "VI LaTeX but not thesis -> DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "làm slide bằng latex nhưng không phải khóa luận"}, "DISAMBIGUATE", None),
        ("EXA-07", "JA anti-trigger 'read deck' (spaced) penalizes keynote", {"output_type": "slide", "language": "en", "style_hint": "minimal read deck"}, "DISAMBIGUATE", None),
        ("EXA-08", "EN trigger 'academic' inside 'academically' ignored", {"output_type": "slide", "language": "en", "style_hint": "academically speaking prepare deck"}, "DISAMBIGUATE", None),
        ("EXA-09", "EN 'not apple or keynote, default'", {"output_type": "slide", "language": "en", "style_hint": "not apple or keynote, use default"}, "ROUTED", "standard-clean", lambda r: (set(r["score_breakdown"]["western-keynote"]["negated_triggers"]) >= {"apple", "keynote"}, "both apple & keynote negated")),
        ("EXA-21", "VI 'không dùng kiểu keynote hay học thuật, làm kiểu nhật'", {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote hay học thuật, làm kiểu nhật"}, "ROUTED", "jp-corporate", lambda r: ("keynote" in r["score_breakdown"]["western-keynote"]["negated_triggers"] and "học thuật" in r["score_breakdown"]["academic-defense"]["negated_triggers"], "both negated, jp routed")),
        ("EXA-22", "VI positive list 'slide mặc định hay tối giản' stays DISAMBIGUATE", {"output_type": "slide", "language": "vi", "style_hint": "slide mặc định hay tối giản"}, "DISAMBIGUATE", None, lambda r: (not r["score_breakdown"]["western-keynote"]["negated_triggers"], "no false negation")),
        ("EXA-10", "JA non-negated お客様向け + 稟議書", {"output_type": "slide", "language": "ja", "style_hint": "お客様向けの稟議書スライドを作成"}, "ROUTED", "jp-corporate"),
        ("EXA-11", "JA prefix negation 非ringi + keynote", {"output_type": "slide", "language": "en", "style_hint": "非ringi Apple keynote"}, "ROUTED", "western-keynote"),
        ("EXA-12", "VI Nhật + nhật ký (one masked, one real)", {"output_type": "slide", "language": "vi", "style_hint": "nhật ký dự án gửi khách hàng Nhật"}, "ROUTED", "jp-corporate"),
        ("EXA-13", "style_id with trailing newline", {"output_type": "slide", "style_id": "jp-corporate\n"}, "ROUTED", "jp-corporate"),
        ("EXA-14", "FIX mode preserves mode=FIX in ROUTED response", {"output_type": "slide", "mode": "FIX", "language": "vi", "style_hint": "sửa slide bảo vệ đồ án"}, "ROUTED", "academic-defense", lambda r: (r["resolved_mode"] == "FIX", "resolved_mode=FIX")),
        ("EXA-15", "FIX mode preserves mode=FIX in DISAMBIGUATE response", {"output_type": "slide", "mode": "FIX", "language": "vi", "style_hint": "sửa slide"}, "DISAMBIGUATE", None, lambda r: (r["resolved_mode"] == "FIX", "resolved_mode=FIX")),
        ("EXA-16", "Duplicate trigger words do not double-boost", {"output_type": "slide", "language": "en", "style_hint": "pitch pitch pitch pitch"}, "ROUTED", "western-keynote", lambda r: (r["confidence"] == 0.75, "confidence=0.75 (no dup boost)")),
        ("EXA-17", "Single-word neutral Vietnamese 'chuẩn mực' vs 'chuẩn'", {"output_type": "slide", "language": "vi", "style_hint": "slide chuẩn cho báo cáo nội bộ"}, "ROUTED", "standard-clean"),
        ("EXA-18", "Non-dict request string", "make slide", "NEEDS_INPUT", None),
        ("EXA-19", "Validation rejects output_type as int", {"output_type": 42, "mode": "GUARD"}, "NEEDS_INPUT", None),
        ("EXA-20", "Validation allows additionalProperties in request", {"mode": "GUARD", "output_type": "slide", "language": "en", "style_hint": "TED keynote", "custom_meta": {"team": "A"}}, "ROUTED", "western-keynote"),
    ]
    for item in extra_cases:
        if len(item) == 5:
            cid, desc, req, st, sty = item
            results.append(_route_case(cid, "13_extra_adversarial", desc, req, st, sty))
        else:
            cid, desc, req, st, sty, ec = item
            results.append(_route_case(cid, "13_extra_adversarial", desc, req, st, sty, extra_check=ec))

    # Extra CLI tests: --stdin, --registry, missing --input file
    with tempfile.TemporaryDirectory() as tmp2:
        tmp_dir2 = Path(tmp2)
        custom_reg_path = tmp_dir2 / "custom_reg.yaml"
        custom_reg_path.write_text(
            "version: '0.1'\nconfidence_threshold: 0.70\nmin_margin: 0.15\nstyles:\n  report:\n    fallback: standard-report\n    packs:\n      standard-report:\n        languages: ['vi', 'en']\n        triggers: ['default']\n        anti_triggers: []\n        skill: 'skills/report-slop/SKILL.md'\n        style_file: 'skills/report-slop/styles/standard-report.yaml'\n        description: 'Default report'\n      jp-horensou:\n        languages: ['ja', 'vi']\n        triggers: ['horensou']\n        anti_triggers: []\n        skill: 'skills/report-slop/SKILL.md'\n        style_file: 'skills/report-slop/styles/jp-horensou.yaml'\n        description: 'JP report'\n",
            encoding="utf-8",
        )
        missing_path = str(tmp_dir2 / "does_not_exist_12345.json")

        def _cli_check2(
            args: list[str], exp_rc: int, check_json: Callable[[dict[str, Any]], bool], exp_desc: str, stdin_text: str | None = None
        ) -> tuple[bool, Any, str]:
            proc = _cli_run(args, stdin_text=stdin_text)
            parsed = json.loads(proc.stdout) if proc.stdout.strip() else {}
            ok = (proc.returncode == exp_rc) and check_json(parsed)
            return ok, {"rc": proc.returncode, "stdout": parsed, "stderr": proc.stderr.strip()}, exp_desc

        results.extend([
            _run_case(
                "CLI-13", "12_cli_e2e", "route_request.py --stdin valid JSON",
                "stdin Apple keynote",
                lambda: _cli_check2(["core/route_request.py", "--stdin", "--validate"], 0, lambda d: d["status"] == "ROUTED" and d["resolved_style_id"] == "western-keynote", "rc=0, ROUTED western-keynote", stdin_text=json.dumps({"mode": "GUARD", "output_type": "slide", "language": "en", "style_hint": "Apple keynote", "brief": "Launch deck"})),
            ),
            _run_case(
                "CLI-14", "12_cli_e2e", "route_request.py --registry custom YAML",
                str(custom_reg_path),
                lambda: _cli_check2(["core/route_request.py", "--registry", str(custom_reg_path), "--output", "report", "--lang", "ja", "--hint", "horensou"], 0, lambda d: d["status"] == "ROUTED" and d["resolved_style_id"] == "jp-horensou", "rc=0, ROUTED jp-horensou"),
            ),
            _run_case(
                "CLI-15", "12_cli_e2e", "validate_input.py missing --input file exits 1",
                missing_path,
                lambda: _cli_check2(["core/validate_input.py", "--input", missing_path], 1, lambda d: d["valid"] is False, "rc=1, valid=False"),
            ),
            _run_case(
                "CLI-16", "12_cli_e2e", "route_request.py missing --registry file exits 1",
                missing_path,
                lambda: _cli_check2(["core/route_request.py", "--registry", missing_path, "--output", "slide"], 1, lambda d: d["status"] == "NEEDS_INPUT", "rc=1, NEEDS_INPUT"),
            ),
        ])

    # ------------------------------------------------------------------
    # 14. Load scope sanity check (AGENTS.md rule 7) via AST
    # ------------------------------------------------------------------
    def _load_scope_check() -> tuple[bool, Any, str]:
        import ast

        src = (ROOT / "core" / "route_request.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        docstrings: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                    docstrings.add(id(node.body[0].value))

        forbidden_hits: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                val = node.value
                if val in {"docs", "evals"} or (val.endswith(".yaml") and "style_registry.yaml" not in val):
                    forbidden_hits.append(val)

        reg = load_registry()
        return (not forbidden_hits) and ("slide" in reg["styles"]), {"forbidden_hits": forbidden_hits}, "no runtime reads of docs/, evals/, styles/*.yaml"

    results.append(_run_case("SEC-01", "14_load_scope", "route_request.py respects AGENTS.md load scope (AST)", "AST check", _load_scope_check))

    # ------------------------------------------------------------------
    # 15. Priority chain (user_prompt > layout > default), retry loop & skill integration
    # ------------------------------------------------------------------
    results.extend([
        _route_case(
            "PRI-01", "15_priority_and_skills", "Explicit user prompt overrides layout_style_id",
            {"output_type": "slide", "style_id": "academic-defense", "layout_style_id": "jp-corporate"},
            "ROUTED", "academic-defense",
            extra_check=lambda r: (r.get("priority_source") == "user_prompt" and r.get("overrode_layout_style") == "jp-corporate", "priority=user_prompt, overrode jp-corporate"),
        ),
        _route_case(
            "PRI-02", "15_priority_and_skills", "Clear user prompt trigger overrides layout_style_id",
            {"output_type": "slide", "language": "en", "style_hint": "Apple keynote pitch", "layout_style_id": "jp-corporate"},
            "ROUTED", "western-keynote",
            extra_check=lambda r: (r.get("priority_source") == "user_prompt" and r.get("overrode_layout_style") == "jp-corporate", "priority=user_prompt, overrode jp-corporate"),
        ),
        _route_case(
            "PRI-03", "15_priority_and_skills", "Tier-2 layout_style_id used when prompt is ambiguous",
            {"output_type": "slide", "language": "vi", "style_hint": "làm slide báo cáo tuần", "layout_style_id": "jp-corporate"},
            "ROUTED", "jp-corporate",
            extra_check=lambda r: (r.get("priority_source") == "layout", "priority=layout"),
        ),
        _route_case(
            "PRI-04", "15_priority_and_skills", "Tier-2 layout_style_id used when prompt is empty",
            {"output_type": "slide", "language": "en", "style_hint": "", "layout_style_id": "academic-defense"},
            "ROUTED", "academic-defense",
            extra_check=lambda r: (r.get("priority_source") == "layout", "priority=layout"),
        ),
        _route_case(
            "PRI-05", "15_priority_and_skills", "Prompt negation overrides layout_style_id -> DISAMBIGUATE",
            {"output_type": "slide", "language": "vi", "style_hint": "không dùng kiểu keynote", "layout_style_id": "western-keynote"},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (r.get("retry_required") is True, "retry_required=True"),
        ),
        _route_case(
            "PRI-06", "15_priority_and_skills", "Prompt anti-trigger overrides layout_style_id -> DISAMBIGUATE",
            {"output_type": "slide", "language": "en", "style_hint": "heavy read-deck", "layout_style_id": "western-keynote"},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (r.get("retry_required") is True, "retry_required=True"),
        ),
        _route_case(
            "PRI-07", "15_priority_and_skills", "Invalid layout_style_id returns NEEDS_INPUT with retry",
            {"output_type": "slide", "style_hint": "", "layout_style_id": "consulting-mbb"},
            "NEEDS_INPUT", None,
            extra_check=lambda r: (r.get("retry_required") is True and "backlog" in r.get("reason", "").lower(), "retry_required & backlog"),
        ),
        _route_case(
            "PRI-08", "15_priority_and_skills", "Empty prompt + no layout + no use_default -> DISAMBIGUATE",
            {"output_type": "slide", "language": "vi", "style_hint": ""},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (r.get("retry_required") is True and r.get("priority_chain") == ["user_prompt", "layout", "default"], "retry_required & priority_chain"),
        ),
        _route_case(
            "PRI-09", "15_priority_and_skills", "Tier-3 default fallback when use_default=True",
            {"output_type": "slide", "language": "vi", "style_hint": "", "use_default": True},
            "ROUTED", "standard-clean",
            extra_check=lambda r: (r.get("priority_source") == "default", "priority=default"),
        ),
        _route_case(
            "PRI-10", "15_priority_and_skills", "layout_style_id beats use_default=True",
            {"output_type": "slide", "language": "vi", "style_hint": "", "layout_style_id": "academic-defense", "use_default": True},
            "ROUTED", "academic-defense",
            extra_check=lambda r: (r.get("priority_source") == "layout", "layout beats default"),
        ),
        _route_case(
            "PRI-11", "15_priority_and_skills", "user_prompt beats both layout_style_id and use_default=True",
            {"output_type": "slide", "language": "en", "style_hint": "TED keynote", "layout_style_id": "academic-defense", "use_default": True},
            "ROUTED", "western-keynote",
            extra_check=lambda r: (r.get("priority_source") == "user_prompt", "prompt beats layout & default"),
        ),
        _validate_case(
            "PRI-12", "15_priority_and_skills", "Validator rejects empty layout_style_id",
            {"mode": "GUARD", "output_type": "slide", "brief": "ok", "layout_style_id": "  "},
            False, expect_error_substr="layout_style_id",
        ),
        _validate_case(
            "PRI-13", "15_priority_and_skills", "Validator rejects non-bool use_default",
            {"mode": "GUARD", "output_type": "slide", "brief": "ok", "use_default": "yes"},
            False, expect_error_substr="use_default",
        ),
    ])

    def _retry_loop_check() -> tuple[bool, Any, str]:
        turn1 = route_request({"output_type": "slide", "mode": "GUARD", "language": "vi", "style_hint": "làm slide dự án"})
        turn2 = route_request({"output_type": "slide", "mode": "GUARD", "language": "vi", "style_hint": "làm slide dự án", "style_id": "jp-corporate"})
        ok = (turn1["status"] == "DISAMBIGUATE" and turn1.get("retry_required") is True
              and turn2["status"] == "ROUTED" and turn2["resolved_style_id"] == "jp-corporate"
              and turn2["priority_source"] == "user_prompt")
        return ok, {"turn1": turn1["status"], "turn2": turn2["status"], "style": turn2.get("resolved_style_id")}, "DISAMBIGUATE(retry) -> ROUTED(user_prompt)"

    results.append(_run_case("PRI-14", "15_priority_and_skills", "Multi-turn retry loop after DISAMBIGUATE", "turn1 ambiguous -> turn2 user chooses jp-corporate", _retry_loop_check))

    def _cli_pri_layout() -> tuple[bool, Any, str]:
        proc = _cli_run(["core/route_request.py", "--output", "slide", "--lang", "vi", "--hint", "báo cáo tuần", "--layout-style", "academic-defense"])
        parsed = json.loads(proc.stdout)
        return (proc.returncode == 0 and parsed["status"] == "ROUTED" and parsed["resolved_style_id"] == "academic-defense" and parsed["priority_source"] == "layout"), parsed, "rc=0, ROUTED layout"

    def _cli_pri_default() -> tuple[bool, Any, str]:
        proc = _cli_run(["core/route_request.py", "--output", "slide", "--lang", "vi", "--hint", "báo cáo tuần", "--use-default"])
        parsed = json.loads(proc.stdout)
        return (proc.returncode == 0 and parsed["status"] == "ROUTED" and parsed["resolved_style_id"] == "standard-clean" and parsed["priority_source"] == "default"), parsed, "rc=0, ROUTED default"

    results.extend([
        _run_case("PRI-15", "15_priority_and_skills", "CLI --layout-style tier 2 routing", "--layout-style academic-defense", _cli_pri_layout),
        _run_case("PRI-16", "15_priority_and_skills", "CLI --use-default tier 3 routing", "--use-default", _cli_pri_default),
    ])

    def _skills_attached_check() -> tuple[bool, Any, str]:
        skill_names = ["style-router", "anti-slop", "slide-slop", "report-slop", "text-slop", "code-slop", "frontend-slop"]
        missing: dict[str, list[str]] = {}
        for name in skill_names:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8").lower()
            checks = {
                "mentions_router": "style-router" in text or "route_request.py" in text,
                "mentions_routed": "routed" in text,
                "mentions_retry": "gọi lại" in text,
                "mentions_priority": "layout" in text and "default" in text and "prompt" in text,
            }
            bad = [k for k, v in checks.items() if not v]
            if bad:
                missing[name] = bad
        return not missing, {"checked": skill_names, "missing": missing}, "all 7 SKILL.md files attach router, retry loop, and priority"

    results.append(_run_case("PRI-17", "15_priority_and_skills", "All 7 SKILL.md files enforce router + retry + priority", "skills/*/SKILL.md", _skills_attached_check))

    # ------------------------------------------------------------------
    # 16. Explicit Canva + style confirmation gate (never silently default)
    # ------------------------------------------------------------------
    academic_brief = "Báo cáo bảo vệ đồ án tốt nghiệp: thực nghiệm mô hình học sâu, công thức LaTeX và bảng kết quả"
    pitch_brief = "Pitch gọi vốn vòng Seed cho nền tảng SaaS quản lý chuỗi cung ứng, 10 slide sân khấu ít chữ tối giản"
    canva_design = "DAHfL1p0oO8"
    canva_url = "https://www.canva.com/design/DAHfL1p0oO8/edit"

    results.extend([
        _route_case(
            "CAN-01",
            "16_canva_style_confirmation",
            "Explicit Canva design + style auto + clear academic brief -> DISAMBIGUATE style question",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": academic_brief, "canva_design_id": canva_design, "template_source": "canva"},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                r.get("retry_required") is True
                and r.get("requires_style_confirmation") is True
                and r.get("resolved_canva_id") == canva_design
                and r.get("resolved_template_source") == "canva_design"
                and r.get("resolution_source") == "explicit_canva"
                and "resolved_style_id" not in r
                and any(q.get("field") == "style_id" and q.get("blocking") is True for q in (r.get("clarification_questions") or []))
                and {c.get("style_id") for c in (r.get("candidates") or [])} >= {"standard-clean", "jp-corporate", "academic-defense", "western-keynote"},
                "explicit_canva preserved, blocking style_id question, 4 active style candidates",
            ),
        ),
        _route_case(
            "CAN-02",
            "16_canva_style_confirmation",
            "Retry with explicit style_id + same Canva design -> ROUTED with Canva preserved",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": academic_brief, "canva_design_id": canva_design, "style_id": "academic-defense", "template_source": "canva"},
            "ROUTED", "academic-defense",
            extra_check=lambda r: (
                r.get("resolved_canva_id") == canva_design
                and r.get("resolved_template_source") == "canva_design"
                and (r.get("template_selection") or {}).get("selected_id") == canva_design
                and (r.get("template_selection") or {}).get("mapped_style_id") == "academic-defense"
                and r.get("priority_source") == "user_prompt",
                "canva id + mapped style preserved",
            ),
        ),
        _route_case(
            "CAN-03",
            "16_canva_style_confirmation",
            "Explicit Canva + layout_style_id resolves ambiguous prompt via layout priority",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "x", "layout_style_id": "academic-defense", "canva_design_id": canva_design, "template_source": "auto"},
            "ROUTED", "academic-defense",
            extra_check=lambda r: (
                r.get("priority_source") == "layout" and r.get("resolved_canva_id") == canva_design and r.get("resolution_source") == "explicit_canva",
                "priority=layout, canva preserved",
            ),
        ),
        _route_case(
            "CAN-04",
            "16_canva_style_confirmation",
            "Explicit Canva + use_default=True resolves fallback with priority default",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "x", "use_default": True, "canva_design_id": canva_design, "template_source": "auto"},
            "ROUTED", "standard-clean",
            extra_check=lambda r: (
                r.get("priority_source") == "default" and r.get("resolved_canva_id") == canva_design and r.get("resolution_source") == "explicit_canva",
                "priority=default, canva preserved",
            ),
        ),
        _route_case(
            "CAN-05",
            "16_canva_style_confirmation",
            "Explicit Canva + require_style_confirmation + clear pitch -> DISAMBIGUATE recommending western-keynote",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": pitch_brief, "canva_design_id": canva_design, "require_style_confirmation": True},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                r.get("recommended_style_id") == "western-keynote"
                and r.get("requires_style_confirmation") is True
                and r.get("resolved_canva_id") == canva_design,
                "recommended=western-keynote, canva preserved",
            ),
        ),
        _route_case(
            "CAN-06",
            "16_canva_style_confirmation",
            "Non-Canva + require_style_confirmation + clear academic brief -> DISAMBIGUATE with style question",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo bảo vệ đồ án tốt nghiệp thực nghiệm học sâu", "require_style_confirmation": True},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                r.get("recommended_style_id") == "academic-defense"
                and r.get("requires_style_confirmation") is True
                and any(q.get("field") == "style_id" and q.get("blocking") is True for q in (r.get("clarification_questions") or [])),
                "recommended=academic-defense, blocking style_id question",
            ),
        ),
        _route_case(
            "CAN-07",
            "16_canva_style_confirmation",
            "Explicit Canva + require_style_confirmation + layout_style_id still forces DISAMBIGUATE",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo bảo vệ đồ án tốt nghiệp thực nghiệm học sâu", "layout_style_id": "academic-defense", "canva_design_id": canva_design, "require_style_confirmation": True},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                r.get("recommended_style_id") == "academic-defense"
                and r.get("resolved_canva_id") == canva_design
                and r.get("requires_style_confirmation") is True,
                "recommended=academic-defense, canva preserved",
            ),
        ),
        _route_case(
            "CAN-08",
            "16_canva_style_confirmation",
            "Explicit Canva URL only + style auto -> DISAMBIGUATE preserving URL",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo tổng kết", "canva_url": canva_url, "template_source": "auto"},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                r.get("resolved_canva_id") == canva_url
                and r.get("resolved_template_source") == "canva_design"
                and r.get("resolution_source") == "explicit_canva",
                "canva_url preserved, DISAMBIGUATE",
            ),
        ),
        _route_case(
            "CAN-09",
            "16_canva_style_confirmation",
            "Explicit Canva + explicit style_id standard-clean routes immediately",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": academic_brief, "style_id": "standard-clean", "canva_design_id": canva_design, "template_source": "auto"},
            "ROUTED", "standard-clean",
            extra_check=lambda r: (
                r.get("priority_source") == "user_prompt"
                and r.get("resolved_canva_id") == canva_design
                and (r.get("template_selection") or {}).get("mapped_style_id") == "standard-clean",
                "priority=user_prompt, canva preserved",
            ),
        ),
        _route_case(
            "CAN-10",
            "16_canva_style_confirmation",
            "DISAMBIGUATE surfaces backlog_styles + note for consulting-mbb",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "Báo cáo tổng kết", "canva_design_id": canva_design, "template_source": "auto"},
            "DISAMBIGUATE", None,
            extra_check=lambda r: (
                any(b.get("style_id") == "consulting-mbb" for b in (r.get("backlog_styles") or []))
                and any("consulting-mbb" in str(q.get("note") or "") for q in (r.get("clarification_questions") or [])),
                "backlog_styles includes consulting-mbb",
            ),
        ),
        _route_case(
            "CAN-11",
            "16_canva_style_confirmation",
            "require_style_confirmation + use_default=True still allows explicit default confirmation",
            {"output_type": "slide", "mode": "GUARD", "language": "vi", "brief": "x", "require_style_confirmation": True, "use_default": True},
            "ROUTED", "standard-clean",
            extra_check=lambda r: (r.get("priority_source") == "default", "priority=default"),
        ),
        _validate_case(
            "CAN-12", "16_canva_style_confirmation", "Validator accepts boolean require_style_confirmation",
            {"mode": "GUARD", "output_type": "slide", "brief": "ok", "require_style_confirmation": True},
            True,
        ),
        _validate_case(
            "CAN-13", "16_canva_style_confirmation", "Validator rejects non-bool require_style_confirmation",
            {"mode": "GUARD", "output_type": "slide", "brief": "ok", "require_style_confirmation": "yes"},
            False, expect_error_substr="require_style_confirmation",
        ),
    ])

    def _cli_canva_confirm() -> tuple[bool, Any, str]:
        proc = _cli_run([
            "core/route_request.py", "--output", "slide", "--mode", "GUARD", "--lang", "vi",
            "--brief", "Báo cáo bảo vệ đồ án tốt nghiệp thực nghiệm học sâu",
            "--canva-design-id", "DAHfL1p0oO8", "--require-style-confirmation", "--validate",
        ])
        parsed = json.loads(proc.stdout)
        ok = (
            proc.returncode == 0
            and parsed.get("status") == "DISAMBIGUATE"
            and parsed.get("resolved_canva_id") == "DAHfL1p0oO8"
            and parsed.get("requires_style_confirmation") is True
            and any(q.get("field") == "style_id" for q in (parsed.get("clarification_questions") or []))
        )
        return ok, parsed, "rc=0, DISAMBIGUATE, canva preserved, style_id clarification"

    def _cli_canva_explicit_style() -> tuple[bool, Any, str]:
        proc = _cli_run([
            "core/route_request.py", "--output", "slide", "--mode", "GUARD", "--lang", "vi",
            "--brief", "Báo cáo bảo vệ đồ án tốt nghiệp thực nghiệm học sâu",
            "--canva-design-id", "DAHfL1p0oO8", "--style", "academic-defense", "--validate",
        ])
        parsed = json.loads(proc.stdout)
        ok = (
            proc.returncode == 0
            and parsed.get("status") == "ROUTED"
            and parsed.get("resolved_style_id") == "academic-defense"
            and parsed.get("resolved_canva_id") == "DAHfL1p0oO8"
            and parsed.get("resolved_template_source") == "canva_design"
        )
        return ok, parsed, "rc=0, ROUTED academic-defense, canva preserved"

    results.extend([
        _run_case("CAN-14", "16_canva_style_confirmation", "CLI --require-style-confirmation forces style question with explicit Canva", "--canva-design-id DAHfL1p0oO8 --require-style-confirmation", _cli_canva_confirm),
        _run_case("CAN-15", "16_canva_style_confirmation", "CLI explicit --style with explicit Canva routes and preserves Canva", "--canva-design-id DAHfL1p0oO8 --style academic-defense", _cli_canva_explicit_style),
    ])

    return results


def _format_actual_short(actual: Any) -> str:
    if not isinstance(actual, dict):
        return repr(actual)
    if "status" in actual:
        parts = [f"status={actual.get('status')}"]
        if "resolved_style_id" in actual:
            parts.append(f"style={actual.get('resolved_style_id')}")
        if "confidence" in actual:
            parts.append(f"conf={actual.get('confidence')}")
        if "margin" in actual:
            parts.append(f"margin={actual.get('margin')}")
        if actual.get("decision_reason"):
            parts.append(f"reason={actual['decision_reason']}")
        if actual.get("ignored_phrases"):
            parts.append(f"ignored={actual['ignored_phrases']}")
        if actual.get("did_you_mean"):
            parts.append(f"did_you_mean={actual['did_you_mean']}")
        if actual.get("reason"):
            parts.append(f"msg={actual['reason']}")
        return " | ".join(parts)
    if "valid" in actual:
        return f"valid={actual['valid']} | errors={actual['errors']} | warnings={actual['warnings']} | missing={actual['missing_fields']}"
    if "rc" in actual:
        out = actual.get("stdout", {})
        inner = _format_actual_short(out) if isinstance(out, dict) else repr(out)
        return f"rc={actual['rc']} | {inner}"
    return json.dumps(actual, ensure_ascii=False)


def write_logs(results: list[dict[str, Any]], total_ms: float) -> dict[str, Any]:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    passed = sum(1 for r in results if r["passed"])
    failed = len(results) - passed

    cat_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0, "total": 0})
    for r in results:
        st = cat_stats[r["category"]]
        st["total"] += 1
        if r["passed"]:
            st["passed"] += 1
        else:
            st["failed"] += 1

    timestamp = datetime.now().isoformat(timespec="seconds")
    report = {
        "timestamp": timestamp,
        "total_cases": len(results),
        "passed": passed,
        "failed": failed,
        "pass_rate": round((passed / len(results)) * 100, 2) if results else 0.0,
        "total_elapsed_ms": round(total_ms, 2),
        "by_category": dict(sorted(cat_stats.items())),
        "cases": results,
    }
    LOG_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "=" * 88,
        "ANTI-SLOP-KIT — STYLE ROUTER & INPUT VALIDATOR FULL TEST LOG",
        f"Timestamp : {timestamp}",
        f"Total     : {len(results)} cases | PASSED: {passed} | FAILED: {failed} | Rate: {report['pass_rate']}%",
        f"Duration  : {report['total_elapsed_ms']} ms",
        "=" * 88,
        "",
        "SUMMARY BY CATEGORY:",
    ]
    for cat, st in sorted(cat_stats.items()):
        mark = "PASS" if st["failed"] == 0 else "FAIL"
        lines.append(f"  [{mark}] {cat:<32} {st['passed']:>3}/{st['total']:<3} passed")
    lines.append("")
    lines.append("-" * 88)
    lines.append("DETAILED CASE LOG:")
    lines.append("-" * 88)

    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        lines.append(f"[{status}] {r['id']} ({r['category']}) — {r['description']} [{r['elapsed_ms']} ms]")
        lines.append(f"  Input   : {json.dumps(r['input'], ensure_ascii=False)}")
        lines.append(f"  Expected: {r['expected']}")
        lines.append(f"  Actual  : {_format_actual_short(r['actual'])}")
        if r["error"]:
            lines.append(f"  Error   : {r['error']}")
        lines.append("")

    if failed > 0:
        lines.append("FAILED CASES SUMMARY:")
        for r in results:
            if not r["passed"]:
                lines.append(f"  - {r['id']}: {r['description']} | expected={r['expected']}")

    LOG_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    t0 = time.perf_counter()
    results = build_all_results()
    total_ms = (time.perf_counter() - t0) * 1000
    report = write_logs(results, total_ms)

    print(f"[STYLE_ROUTER_SUITE] {report['passed']}/{report['total_cases']} cases passed ({report['pass_rate']}%) in {report['total_elapsed_ms']} ms")
    for cat, st in sorted(report["by_category"].items()):
        mark = "PASS" if st["failed"] == 0 else "FAIL"
        print(f"  [{mark}] {cat:<32} {st['passed']:>3}/{st['total']:<3}")
    print(f"[LOG_TXT]  {LOG_TXT.relative_to(ROOT)}")
    print(f"[LOG_JSON] {LOG_JSON.relative_to(ROOT)}")

    if report["failed"] > 0:
        for r in results:
            if not r["passed"]:
                print(f"[FAIL] {r['id']}: {r['description']} -> expected {r['expected']} | got {_format_actual_short(r['actual'])}")
        sys.exit(1)


if __name__ == "__main__":
    main()
