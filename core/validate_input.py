"""Validate incoming request dictionaries against schemas/request.schema.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REQUEST_SCHEMA = ROOT / "schemas" / "request.schema.json"


def validate_request(payload: dict[str, Any]) -> list[str]:
    schema = json.loads(REQUEST_SCHEMA.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    errors = [f"{'.'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in validator.iter_errors(payload)]

    mode = payload.get("mode")
    if mode == "FIX" and not payload.get("target_path"):
        errors.append("target_path: Bắt buộc khi mode=FIX.")
    if mode == "GUARD" and not (payload.get("brief") or payload.get("target_path")):
        errors.append("brief: Cần brief hoặc target_path (source) khi mode=GUARD.")
    return errors
