"""Validate incoming anti-slop-kit request payloads against schemas/request.schema.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REQUEST_SCHEMA = ROOT / "schemas" / "request.schema.json"

SLIDE_FORMATS = {"pptx", "html", "both"}
SLIDE_EXTENSIONS = {".pptx", ".ppt", ".html", ".htm"}
PROTECTED_RULE_KEYS = (
    "preserve_numbers",
    "preserve_dates",
    "preserve_urls_and_paths",
    "preserve_negations",
    "preserve_code_logic",
)


def load_schema() -> dict[str, Any]:
    return json.loads(REQUEST_SCHEMA.read_text(encoding="utf-8"))


def _clean_str(val: Any) -> str:
    return val.strip() if isinstance(val, str) else ""


def validate_request_detailed(payload: Any, *, check_paths: bool = False) -> dict[str, Any]:
    """Validate a request payload and return errors, warnings, missing_fields, and normalized copy."""
    if not isinstance(payload, dict):
        return {
            "valid": False,
            "errors": ["<root>: Payload phải là JSON object (dict)."],
            "warnings": [],
            "missing_fields": ["mode", "output_type"],
            "normalized": None,
        }

    schema = load_schema()
    validator = Draft202012Validator(schema)
    errors: list[str] = []
    warnings: list[str] = []
    missing_fields: list[str] = []

    for err in sorted(validator.iter_errors(payload), key=lambda e: list(map(str, e.path))):
        loc = ".".join(map(str, err.path)) or "<root>"
        errors.append(f"{loc}: {err.message}")
        if err.validator == "required" and isinstance(err.validator_value, list):
            for req in err.validator_value:
                if req not in payload and req not in missing_fields:
                    missing_fields.append(req)

    normalized: dict[str, Any] = dict(payload)
    for field in (
        "request_id",
        "mode",
        "output_type",
        "output_format",
        "language",
        "style_id",
        "layout_style_id",
        "style_hint",
        "audience",
        "brief",
        "target_path",
        "evidence_dir",
    ):
        if field in normalized and isinstance(normalized[field], str):
            normalized[field] = normalized[field].strip()

    mode = normalized.get("mode")
    output_type = normalized.get("output_type")
    output_format = normalized.get("output_format")
    language = normalized.get("language")
    style_id = normalized.get("style_id")
    layout_style_id = payload.get("layout_style_id")
    use_default = payload.get("use_default")
    require_style_confirmation = payload.get("require_style_confirmation")
    brief = _clean_str(normalized.get("brief"))
    target_path = _clean_str(normalized.get("target_path"))
    evidence_dir = _clean_str(normalized.get("evidence_dir"))

    if "style_id" in payload and isinstance(payload.get("style_id"), str) and not _clean_str(style_id):
        errors.append("style_id: Không được để chuỗi rỗng (dùng 'auto' để tự chọn).")

    if "layout_style_id" in payload and layout_style_id is not None:
        if not isinstance(layout_style_id, str) or not layout_style_id.strip():
            errors.append("layout_style_id: Phải là chuỗi style_id hợp lệ khác rỗng.")

    if "use_default" in payload and not isinstance(use_default, bool):
        errors.append("use_default: Phải là boolean (true/false).")

    if "require_style_confirmation" in payload and not isinstance(require_style_confirmation, bool):
        errors.append("require_style_confirmation: Phải là boolean (true/false).")

    if mode == "FIX" and not target_path:
        msg = "target_path: Bắt buộc khi mode=FIX."
        if msg not in errors:
            errors.append(msg)
        if "target_path" not in missing_fields:
            missing_fields.append("target_path")

    if mode == "GUARD" and not (brief or target_path):
        msg = "brief: Cần brief hoặc target_path (source) khi mode=GUARD."
        if msg not in errors:
            errors.append(msg)
        if "brief" not in missing_fields:
            missing_fields.append("brief")

    if "evidence_dir" in payload and isinstance(payload.get("evidence_dir"), str) and not evidence_dir:
        warnings.append("evidence_dir: Chuỗi rỗng — dữ kiện sẽ không có thư mục nguồn để đối chiếu.")

    if output_type == "auto":
        warnings.append("output_type: Đang để 'auto'; nên chỉ định rõ slide, report, text, code hoặc frontend.")

    if language == "multi":
        warnings.append("language: Chế độ 'multi' cần gợi ý phong cách rõ để Router chọn chính xác.")

    if output_type == "slide" and isinstance(output_format, str) and output_format not in SLIDE_FORMATS:
        warnings.append(
            f"output_format: '{output_format}' không khớp output_type='slide' (nên dùng pptx, html hoặc both)."
        )

    if mode == "FIX" and output_type == "slide" and target_path:
        ext = Path(target_path).suffix.lower()
        if ext and ext not in SLIDE_EXTENSIONS:
            warnings.append(
                f"target_path: Phần mở rộng '{ext}' không giống file slide (.pptx/.html)."
            )

    protected = normalized.get("protected_rules")
    if isinstance(protected, dict):
        for key in PROTECTED_RULE_KEYS:
            if protected.get(key) is False:
                warnings.append(
                    f"protected_rules.{key}: Đã tắt bảo vệ — chỉ nên dùng khi người dùng yêu cầu rõ."
                )

    if check_paths:
        if target_path and not Path(target_path).exists():
            warnings.append(f"target_path: Không tìm thấy đường dẫn '{target_path}'.")
        if evidence_dir and not Path(evidence_dir).exists():
            warnings.append(f"evidence_dir: Không tìm thấy thư mục '{evidence_dir}'.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "missing_fields": missing_fields,
        "normalized": normalized if len(errors) == 0 else None,
    }


def validate_request(payload: dict[str, Any]) -> list[str]:
    """Return a list of validation error messages (empty list when valid)."""
    return validate_request_detailed(payload)["errors"]


def _build_payload_from_args(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if args.mode is not None:
        payload["mode"] = args.mode
    if args.output is not None:
        payload["output_type"] = args.output
    if args.output_format is not None:
        payload["output_format"] = args.output_format
    if args.lang is not None:
        payload["language"] = args.lang
    if args.style is not None:
        payload["style_id"] = args.style
    if args.hint is not None:
        payload["style_hint"] = args.hint
    if args.audience is not None:
        payload["audience"] = args.audience
    if args.brief is not None:
        payload["brief"] = args.brief
    if args.target is not None:
        payload["target_path"] = args.target
    if args.evidence_dir is not None:
        payload["evidence_dir"] = args.evidence_dir
    return payload


def _load_payload(args: argparse.Namespace) -> Any:
    if args.stdin:
        return json.loads(sys.stdin.read())
    if args.input:
        return json.loads(Path(args.input).read_text(encoding="utf-8"))
    return _build_payload_from_args(args)


def _emit(data: dict[str, Any], out_path: str) -> None:
    rendered = json.dumps(data, ensure_ascii=False, indent=2)
    if out_path:
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an anti-slop-kit request payload.")
    parser.add_argument("--input", default="", help="Path to request JSON file.")
    parser.add_argument("--stdin", action="store_true", help="Read request JSON from stdin.")
    parser.add_argument("--mode", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--format", dest="output_format", default=None)
    parser.add_argument("--lang", default=None)
    parser.add_argument("--style", default=None)
    parser.add_argument("--hint", default=None)
    parser.add_argument("--audience", default=None)
    parser.add_argument("--brief", default=None)
    parser.add_argument("--target", default=None)
    parser.add_argument("--evidence-dir", dest="evidence_dir", default=None)
    parser.add_argument("--check-paths", action="store_true", help="Warn if target_path/evidence_dir do not exist.")
    parser.add_argument("--out", default="", help="Optional path to write validation report JSON.")
    args = parser.parse_args()

    try:
        payload = _load_payload(args)
    except Exception as exc:
        _emit(
            {
                "valid": False,
                "errors": [f"<input>: Không đọc được JSON đầu vào ({exc})."],
                "warnings": [],
                "missing_fields": [],
                "normalized": None,
            },
            args.out,
        )
        sys.exit(1)

    report = validate_request_detailed(payload, check_paths=args.check_paths)
    _emit(report, args.out)
    sys.exit(0 if report["valid"] else 1)


if __name__ == "__main__":
    main()
