"""Style Router — deterministic request routing before running any anti-slop skill.

Runtime Load Scope: only reads contracts/style_registry.yaml (and schemas/request.schema.json
when validation is requested via --validate). Never reads docs/, evals/, or styles/*.yaml.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "contracts" / "style_registry.yaml"

VALID_MODES = {"GUARD", "FIX"}
CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
WORD_BOUNDARY_LEFT = r"(?<![0-9a-zà-ỹ_])"
WORD_BOUNDARY_RIGHT = r"(?![0-9a-zà-ỹ_])"
MULTI_SPACE_RE = re.compile(r"\s+")

# Common Vietnamese homonym idioms where a single-word trigger appears with a different meaning.
FALSE_FRIEND_PHRASES: tuple[str, ...] = (
    "cập nhật",
    "chủ nhật",
    "sinh nhật",
    "nhật ký",
    "nhật thực",
    "nhật báo",
    "thường nhật",
    "nhật lệnh",
    "nhật trình",
    "chuẩn bị",
    "chuẩn đoán",
)

# Clause boundary markers that stop negation scope from leaking across independent clauses.
CLAUSE_BREAK_RE = re.compile(
    r"[,.;!?:\n—–/()\[\]]"
    r"|\b(?:mà|nhưng|tuy nhiên|thay vào đó|chuyển sang|but|however|instead|rather|whereas)\b"
    r"|(?:ですが|しかし|ただし|一方|そして)"
)

EN_NEG_PREFIX_RE = re.compile(
    r"\b(?:not|no|never|without|avoid|avoiding|skip|exclude|excluding|don't|dont|do\s+not|instead\s+of|rather\s+than|non)"
    r"(?:\s+(?:a|an|the|any|too|very|using|use|follow|following|making|make|like|style|styles|for|with|in|of|be|being|or|nor)){0,5}\s+$"
)

VI_NEG_PREFIX_RE = re.compile(
    r"(?<![0-9a-zà-ỹ_])(?:không|ko|chẳng|đừng|tránh|bỏ\s+qua|bỏ|loại\s+trừ|chưa\s+muốn)"
    r"(?:\s+(?:phải|dùng|sử\s+dụng|theo|làm|chọn|viết|tạo|đặt|có|là|kiểu|dạng|phong\s+cách|style|bản|muốn|cần|quá|như|cho|hoặc|hay)){0,6}\s+$"
)

JA_NEG_PREFIX_RE = re.compile(r"(?:非|脱)\s*$")
JA_NEG_SUFFIX_RE = re.compile(
    r"^\s*(?:ではない|じゃない|ではなく|じゃなくて|なし|不要|以外|を避ける|を使わない|は避ける|はやめる|は使わない)"
)

BACKLOG_STYLES: dict[str, str] = {
    "consulting-mbb": "Đã đưa vào backlog sau v1.0 (không còn trong routing Sprint 1).",
}

NEGATED_TRIGGER_PENALTY = 0.35
ANTI_TRIGGER_PENALTY = 0.50


def load_registry(registry_path: Path | None = None) -> dict[str, Any]:
    path = registry_path or REGISTRY_PATH
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "styles" not in data:
        raise ValueError(f"Invalid style registry format: {path}")
    return data


def _normalize_text(text: str) -> str:
    # NFKC converts full-width ASCII (e.g. ＪＰ, １０／２０／３０) and composes NFD Vietnamese to NFC.
    norm = unicodedata.normalize("NFKC", text).lower()
    return MULTI_SPACE_RE.sub(" ", norm).strip()


def _safe_str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _build_pattern(trigger: str) -> re.Pattern[str]:
    norm_t = _normalize_text(trigger)
    if CJK_RE.search(norm_t):
        return re.compile(re.escape(norm_t))

    if "-" in norm_t:
        parts = [re.escape(p) for p in norm_t.split("-") if p]
        body = r"[\s\-]+".join(parts)
    elif "/" in norm_t:
        parts = [re.escape(p) for p in norm_t.split("/") if p]
        body = r"\s*[\/\-]\s*".join(parts)
    else:
        body = r"\s+".join(re.escape(p) for p in norm_t.split())

    return re.compile(f"{WORD_BOUNDARY_LEFT}{body}{WORD_BOUNDARY_RIGHT}")


def _mask_false_friends(text: str) -> tuple[str, list[str]]:
    masked = text
    ignored: list[str] = []
    for phrase in FALSE_FRIEND_PHRASES:
        norm_p = _normalize_text(phrase)
        pat = re.compile(f"{WORD_BOUNDARY_LEFT}{re.escape(norm_p)}{WORD_BOUNDARY_RIGHT}")
        if pat.search(masked):
            ignored.append(phrase)
            masked = pat.sub(lambda m: " " * len(m.group(0)), masked)
    return masked, ignored


EN_COORD_CONJ_RE = re.compile(
    r"\b(?:or|nor)\s+(?:a\s+|an\s+|the\s+|style\s+|like\s+|using\s+|use\s+)?$"
)
VI_COORD_CONJ_RE = re.compile(
    r"(?<![0-9a-zà-ỹ_])(?:hay|hoặc|lẫn)\s+(?:kiểu\s+|dạng\s+|phong\s+cách\s+|style\s+|bản\s+|dùng\s+)?$"
)


def _has_neg_prefix(prefix: str) -> bool:
    return bool(
        EN_NEG_PREFIX_RE.search(prefix)
        or VI_NEG_PREFIX_RE.search(prefix)
        or JA_NEG_PREFIX_RE.search(prefix)
    )


def _is_negated(text: str, start: int, end: int) -> bool:
    before_window = text[max(0, start - 80):start]
    breaks = list(CLAUSE_BREAK_RE.finditer(before_window))
    if breaks:
        before_window = before_window[breaks[-1].end():]

    if _has_neg_prefix(before_window):
        return True

    # Handle simple coordinated negation lists (e.g. "không dùng keynote hay học thuật", "not apple or keynote").
    conj_match = EN_COORD_CONJ_RE.search(before_window) or VI_COORD_CONJ_RE.search(before_window)
    if conj_match:
        head = before_window[:conj_match.start()].rstrip()
        # Verify the clause segment contains a negator right before 1-3 coordinated words.
        en_coord_neg = re.search(
            r"\b(?:not|no|never|without|avoid|avoiding|skip|exclude|don't|dont|do\s+not|instead\s+of|rather\s+than)\b(?:\s+\S+){1,5}$",
            head,
        )
        vi_coord_neg = re.search(
            r"(?<![0-9a-zà-ỹ_])(?:không|ko|chẳng|đừng|tránh|bỏ\s+qua|loại\s+trừ)(?![0-9a-zà-ỹ_])(?:\s+\S+){1,6}$",
            head,
        )
        if en_coord_neg or vi_coord_neg:
            return True

    after_window = text[end:min(len(text), end + 24)]
    if JA_NEG_SUFFIX_RE.search(after_window):
        return True

    return False


def _evaluate_terms(text: str, terms: list[str]) -> tuple[list[str], list[str]]:
    positive: list[str] = []
    negated: list[str] = []
    seen: set[str] = set()

    for raw_term in terms:
        if not isinstance(raw_term, str) or not raw_term.strip():
            continue
        key = _normalize_text(raw_term)
        if key in seen:
            continue
        seen.add(key)

        pat = _build_pattern(raw_term)
        matches = list(pat.finditer(text))
        if not matches:
            continue

        # Treat term as positive if at least one occurrence is non-negated.
        if any(not _is_negated(text, m.start(), m.end()) for m in matches):
            positive.append(raw_term)
        else:
            negated.append(raw_term)

    return positive, negated


def _combine_request_text(request: dict[str, Any]) -> str:
    parts = [
        _safe_str(request.get("style_hint")),
        _safe_str(request.get("audience")),
        _safe_str(request.get("brief")),
    ]
    return _normalize_text(" ".join(p for p in parts if p.strip()))


def _resolve_output_type(request: dict[str, Any], reg: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    if "output_type" not in request:
        output_type = "slide"
    else:
        raw_out = request.get("output_type")
        if not isinstance(raw_out, str) or not raw_out.strip():
            return None, {
                "status": "NEEDS_INPUT",
                "reason": "Thiếu hoặc sai kiểu output_type.",
                "available_outputs": list(reg["styles"].keys()),
            }
        output_type = raw_out.strip().lower()

    if output_type == "auto":
        return None, {
            "status": "NEEDS_INPUT",
            "reason": "output_type đang để 'auto' — cần chỉ định rõ output hỗ trợ.",
            "available_outputs": list(reg["styles"].keys()),
        }

    if output_type not in reg["styles"]:
        return None, {
            "status": "NEEDS_INPUT",
            "reason": f"Output '{output_type}' chưa có trong style_registry.yaml.",
            "available_outputs": list(reg["styles"].keys()),
        }

    return output_type, None


def _resolve_mode(request: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    if "mode" not in request:
        return "GUARD", None
    raw_mode = request.get("mode")
    if not isinstance(raw_mode, str) or raw_mode.strip() not in VALID_MODES:
        return None, {
            "status": "NEEDS_INPUT",
            "reason": f"mode '{raw_mode}' không hợp lệ (chỉ chấp nhận GUARD hoặc FIX).",
        }
    return raw_mode.strip(), None


PRIORITY_CHAIN = ["user_prompt", "layout", "default"]


def _resolve_layout_style(
    request: dict[str, Any], packs: dict[str, Any]
) -> tuple[str | None, dict[str, Any] | None]:
    """Validate optional layout/spec style fallback (tier 2, below user prompt and above default)."""
    if "layout_style_id" not in request or request.get("layout_style_id") is None:
        return None, None
    raw_layout = request.get("layout_style_id")
    if not isinstance(raw_layout, str) or not raw_layout.strip():
        return None, {
            "status": "NEEDS_INPUT",
            "reason": "layout_style_id không được để rỗng.",
            "candidates": list(packs.keys()),
            "retry_required": True,
        }
    key = raw_layout.strip().lower()
    canonical_map = {sid.lower(): sid for sid in packs}
    if key not in canonical_map:
        reason = f"layout_style_id '{key}' không tồn tại trong style_registry.yaml."
        if key in BACKLOG_STYLES:
            reason = f"{reason} {BACKLOG_STYLES[key]}"
        resp: dict[str, Any] = {
            "status": "NEEDS_INPUT",
            "reason": reason,
            "candidates": list(packs.keys()),
            "retry_required": True,
        }
        close = difflib.get_close_matches(key.replace("_", "-"), list(packs.keys()), n=2, cutoff=0.6)
        if close:
            resp["did_you_mean"] = close
        return None, resp
    return canonical_map[key], None


def route_request(request: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministically route a request using priority: user_prompt > layout > default.

    Returns NEEDS_INPUT or DISAMBIGUATE with retry_required=True whenever input is missing
    or ambiguous, so skills ask the user and re-run the router before executing.
    """
    if not isinstance(request, dict):
        return {
            "status": "NEEDS_INPUT",
            "reason": "Request phải là JSON object (dict).",
            "retry_required": True,
        }

    reg = registry or load_registry()
    mode, mode_err = _resolve_mode(request)
    if mode_err is not None:
        mode_err["retry_required"] = True
        return mode_err

    output_type, out_err = _resolve_output_type(request, reg)
    if out_err is not None:
        out_err["retry_required"] = True
        return out_err
    assert output_type is not None and mode is not None

    bucket = reg["styles"][output_type]
    packs: dict[str, Any] = bucket["packs"]
    fallback_style = bucket["fallback"]

    layout_style, layout_err = _resolve_layout_style(request, packs)
    if layout_err is not None:
        return layout_err

    if "style_id" in request and request.get("style_id") is not None:
        raw_explicit = request.get("style_id")
        if not isinstance(raw_explicit, str) or not raw_explicit.strip():
            return {
                "status": "NEEDS_INPUT",
                "reason": "style_id không được để rỗng (dùng 'auto' để Router tự chọn).",
                "candidates": list(packs.keys()),
                "retry_required": True,
            }
        explicit = raw_explicit.strip().lower()
    else:
        explicit = "auto"

    # Tier 1a: Explicit style_id from user prompt always overrides layout and default.
    if explicit != "auto":
        canonical_map = {sid.lower(): sid for sid in packs}
        if explicit in canonical_map:
            style_id = canonical_map[explicit]
            pack = packs[style_id]
            reasons = [f"Explicit style_id={style_id} (priority: user_prompt)"]
            result: dict[str, Any] = {
                "status": "ROUTED",
                "resolved_mode": mode,
                "resolved_output": output_type,
                "resolved_style_id": style_id,
                "priority_source": "user_prompt",
                "priority_chain": PRIORITY_CHAIN,
                "confidence": 1.0,
                "margin": 1.0,
                "decision_reason": reasons,
                "skill_entry": pack["skill"],
                "style_file": pack["style_file"],
                "fallback_style": fallback_style,
                "ignored_phrases": [],
                "score_breakdown": {style_id: {"score": 1.0, "reasons": reasons}},
            }
            if layout_style and layout_style != style_id:
                result["overrode_layout_style"] = layout_style
            return result

        reason = f"style_id '{explicit}' không tồn tại cho output '{output_type}'."
        if explicit in BACKLOG_STYLES:
            reason = f"{reason} {BACKLOG_STYLES[explicit]}"
        close = difflib.get_close_matches(explicit.replace("_", "-"), list(packs.keys()), n=2, cutoff=0.6)
        resp: dict[str, Any] = {
            "status": "NEEDS_INPUT",
            "reason": reason,
            "candidates": list(packs.keys()),
            "retry_required": True,
        }
        if close:
            resp["did_you_mean"] = close
        return resp

    raw_text = _combine_request_text(request)
    masked_text, ignored_phrases = _mask_false_friends(raw_text)

    raw_lang = request.get("language")
    lang = raw_lang.strip().lower() if isinstance(raw_lang, str) and raw_lang.strip() else "vi"

    scored: list[tuple[float, str, dict[str, Any]]] = []
    breakdown: dict[str, dict[str, Any]] = {}

    for style_id, pack in packs.items():
        score = 0.0
        reasons: list[str] = []

        matched_triggers, negated_triggers = _evaluate_terms(masked_text, pack.get("triggers", []))
        matched_anti, negated_anti = _evaluate_terms(masked_text, pack.get("anti_triggers", []))

        pack_langs = [str(l).lower() for l in pack.get("languages", [])]
        if lang in pack_langs:
            score += 0.25
            reasons.append(f"language={lang} (+0.25)")
        elif lang == "multi" and matched_triggers:
            score += 0.25
            reasons.append("language=multi with trigger (+0.25)")

        if matched_triggers:
            boost = min(0.75, 0.50 + 0.12 * (len(matched_triggers) - 1))
            score += boost
            reasons.append(f"triggers={matched_triggers} (+{boost:.2f})")

        if negated_triggers:
            penalty = min(0.75, NEGATED_TRIGGER_PENALTY * len(negated_triggers))
            score -= penalty
            reasons.append(f"negated_triggers={negated_triggers} (-{penalty:.2f})")

        if matched_anti:
            score -= ANTI_TRIGGER_PENALTY
            reasons.append(f"anti_triggers={matched_anti} (-{ANTI_TRIGGER_PENALTY:.2f})")

        if negated_anti:
            reasons.append(f"negated_anti_triggers={negated_anti} (ignored)")

        final_score = round(max(0.0, min(1.0, score)), 2)
        entry = {
            "score": final_score,
            "reasons": reasons,
            "matched_triggers": matched_triggers,
            "negated_triggers": negated_triggers,
            "matched_anti_triggers": matched_anti,
            "negated_anti_triggers": negated_anti,
        }
        breakdown[style_id] = entry
        scored.append((final_score, style_id, entry))

    scored.sort(key=lambda x: (-x[0], x[1]))
    top_score, top_id, top_entry = scored[0]
    second_score = scored[1][0] if len(scored) > 1 else 0.0
    margin = round(top_score - second_score, 2)

    threshold = float(reg.get("confidence_threshold", 0.70))
    min_margin = float(reg.get("min_margin", 0.15))

    # Tier 1b: Clear intent from user prompt cues overrides layout and default.
    if top_score >= threshold and margin >= min_margin:
        pack = packs[top_id]
        result = {
            "status": "ROUTED",
            "resolved_mode": mode,
            "resolved_output": output_type,
            "resolved_style_id": top_id,
            "priority_source": "user_prompt",
            "priority_chain": PRIORITY_CHAIN,
            "confidence": top_score,
            "margin": margin,
            "decision_reason": top_entry["reasons"],
            "skill_entry": pack["skill"],
            "style_file": pack["style_file"],
            "fallback_style": fallback_style,
            "ignored_phrases": ignored_phrases,
            "score_breakdown": breakdown,
        }
        if layout_style and layout_style != top_id:
            result["overrode_layout_style"] = layout_style
        return result

    # Tier 2: Layout/spec style fallback applies only when prompt gives no clear style and does not negate it.
    if layout_style:
        layout_info = breakdown[layout_style]
        if not layout_info["negated_triggers"] and not layout_info["matched_anti_triggers"]:
            pack = packs[layout_style]
            return {
                "status": "ROUTED",
                "resolved_mode": mode,
                "resolved_output": output_type,
                "resolved_style_id": layout_style,
                "priority_source": "layout",
                "priority_chain": PRIORITY_CHAIN,
                "confidence": max(0.85, layout_info["score"]),
                "margin": margin,
                "decision_reason": [f"Inherited layout_style_id={layout_style} (priority: layout)"],
                "skill_entry": pack["skill"],
                "style_file": pack["style_file"],
                "fallback_style": fallback_style,
                "ignored_phrases": ignored_phrases,
                "score_breakdown": breakdown,
            }

    # Tier 3: Default fallback only when explicitly approved (never guess silently on ambiguous prompts).
    if request.get("use_default") is True:
        pack = packs[fallback_style]
        return {
            "status": "ROUTED",
            "resolved_mode": mode,
            "resolved_output": output_type,
            "resolved_style_id": fallback_style,
            "priority_source": "default",
            "priority_chain": PRIORITY_CHAIN,
            "confidence": 0.5,
            "margin": margin,
            "decision_reason": [f"Default fallback style_id={fallback_style} (priority: default)"],
            "skill_entry": pack["skill"],
            "style_file": pack["style_file"],
            "fallback_style": fallback_style,
            "ignored_phrases": ignored_phrases,
            "score_breakdown": breakdown,
        }

    candidates = [
        {
            "style_id": sid,
            "score": sc,
            "description": packs[sid]["description"],
            "matched_triggers": info["matched_triggers"],
        }
        for sc, sid, info in scored[:3]
    ]
    return {
        "status": "DISAMBIGUATE",
        "resolved_mode": mode,
        "resolved_output": output_type,
        "priority_chain": PRIORITY_CHAIN,
        "confidence": top_score,
        "margin": margin,
        "retry_required": True,
        "question": "Yêu cầu chưa rõ phong cách — bạn chọn 1 trong các style sau rồi gọi lại router:",
        "candidates": candidates,
        "fallback_style": fallback_style,
        "ignored_phrases": ignored_phrases,
        "score_breakdown": breakdown,
    }


def _emit(result: dict[str, Any], out_path: str) -> None:
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if out_path:
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main() -> None:
    parser = argparse.ArgumentParser(description="Route an anti-slop-kit request to the right style pack.")
    parser.add_argument("--input", default="", help="Path to request JSON file.")
    parser.add_argument("--stdin", action="store_true", help="Read request JSON from stdin.")
    parser.add_argument("--output", default="slide")
    parser.add_argument("--mode", default="GUARD", choices=["GUARD", "FIX"])
    parser.add_argument("--format", dest="output_format", default=None)
    parser.add_argument("--lang", default="vi")
    parser.add_argument("--style", default="auto")
    parser.add_argument("--layout-style", dest="layout_style", default=None, help="Tier-2 style_id inherited from layout/spec.")
    parser.add_argument("--use-default", dest="use_default", action="store_true", help="Allow tier-3 default fallback after asking user.")
    parser.add_argument("--hint", default="")
    parser.add_argument("--audience", default="")
    parser.add_argument("--brief", default="")
    parser.add_argument("--target", default="")
    parser.add_argument("--evidence-dir", dest="evidence_dir", default="")
    parser.add_argument("--validate", action="store_true", help="Validate request against schema before routing.")
    parser.add_argument("--registry", default="", help="Optional path to custom style_registry.yaml.")
    parser.add_argument("--out", default="", help="Optional output path (e.g. .anti-slop/routing_plan.json).")
    args = parser.parse_args()

    try:
        if args.stdin:
            request = json.loads(sys.stdin.read())
        elif args.input:
            request = json.loads(Path(args.input).read_text(encoding="utf-8"))
        else:
            request = {
                "output_type": args.output,
                "mode": args.mode,
                "language": args.lang,
                "style_id": args.style,
                "style_hint": args.hint,
                "audience": args.audience,
                "brief": args.brief,
                "target_path": args.target,
            }
            if args.layout_style is not None:
                request["layout_style_id"] = args.layout_style
            if args.use_default:
                request["use_default"] = True
            if args.output_format is not None:
                request["output_format"] = args.output_format
            if args.evidence_dir:
                request["evidence_dir"] = args.evidence_dir
    except Exception as exc:
        _emit({"status": "NEEDS_INPUT", "reason": f"Không đọc được JSON đầu vào ({exc})."}, args.out)
        sys.exit(1)

    if args.validate:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from core.validate_input import validate_request_detailed

        validation = validate_request_detailed(request)
        if not validation["valid"]:
            _emit(
                {
                    "status": "NEEDS_INPUT",
                    "reason": "Request không hợp lệ theo schema.",
                    "input_errors": validation["errors"],
                    "missing_fields": validation["missing_fields"],
                    "warnings": validation["warnings"],
                    "retry_required": True,
                },
                args.out,
            )
            sys.exit(1)
        request = validation["normalized"] or request

    try:
        registry = load_registry(Path(args.registry)) if args.registry else None
    except Exception as exc:
        _emit({"status": "NEEDS_INPUT", "reason": f"Không đọc được style_registry ({exc})."}, args.out)
        sys.exit(1)

    result = route_request(request, registry=registry)
    _emit(result, args.out)


if __name__ == "__main__":
    main()
