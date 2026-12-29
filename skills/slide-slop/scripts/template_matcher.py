"""Content-driven template profiler, local matcher, and Canva candidate ranker for slide-slop.

Philosophy: anti-slop guards factual integrity, clarity, and visual discipline; it must NOT
lock every deck into a single fixed template. This module profiles user content, scores local
archetypes, and ranks Canva Brand Templates / Designs returned by Canva MCP searches.

Usage:
    python skills/slide-slop/scripts/template_matcher.py profile \\
        --brief "Pitch gọi vốn SaaS..." --lang vi --out .anti-slop/content_profile.json

    python skills/slide-slop/scripts/template_matcher.py match-local \\
        --profile .anti-slop/content_profile.json --out .anti-slop/template_selection.json

    python skills/slide-slop/scripts/template_matcher.py rank-canva \\
        --profile .anti-slop/content_profile.json \\
        --brand-templates-json .anti-slop/canva_brand_templates.json \\
        --designs-json .anti-slop/canva_designs.json \\
        --brand-kits-json .anti-slop/canva_brand_kits.json \\
        --out .anti-slop/template_selection.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_ARCHETYPES_PATH = SKILL_DIR / "templates" / "archetypes.yaml"
DEFAULT_REGISTRY_PATH = ROOT / "contracts" / "style_registry.yaml"

DEFAULT_THRESHOLDS = {
    "auto_select_threshold": 0.70,
    "auto_select_min_margin": 0.15,
    "disambiguate_threshold": 0.50,
}

STOPWORDS = {
    # Vietnamese
    "cho", "cua", "và", "các", "những", "một", "có", "không", "được", "trong", "với", "này", "đó",
    "là", "của", "thì", "mà", "để", "từ", "đến", "theo", "về", "khi", "như", "tại", "ra", "vào",
    "lên", "xuống", "sang", "bằng", "hoặc", "nếu", "nhưng", "vì", "do", "đã", "đang", "sẽ", "rất",
    "cần", "làm", "giúp", "tôi", "mình", "bạn", "trên", "dưới", "giữa", "sau", "trước", "cùng",
    "slide", "thuyết", "trình", "bài", "nội", "dung", "mới", "nhất", "phù", "hợp", "gọn", "đẹp",
    # Accent-stripped Vietnamese stopwords (tokens produced by _tokenize)
    "va", "cua", "cac", "nhung", "mot", "co", "khong", "duoc", "trong", "voi", "nay",
    "la", "thi", "ma", "de", "tu", "den", "theo", "ve", "khi", "nhu", "tai", "ra", "vao",
    "len", "xuong", "sang", "bang", "hoac", "neu", "vi", "da", "dang", "se", "rat",
    "can", "lam", "giup", "toi", "minh", "ban", "tren", "duoi", "giua", "sau", "truoc", "cung",
    "thuyet", "trinh", "bai", "noi", "dung", "moi", "nhat", "phu", "hop", "gon", "dep",
    "bao", "cao", "gom",
    # English
    "the", "and", "for", "with", "from", "that", "this", "into", "onto", "about", "over", "under",
    "are", "was", "were", "will", "shall", "can", "could", "should", "would", "have", "has", "had",
    "not", "but", "or", "nor", "yet", "into", "than", "then", "when", "where", "what", "which", "who",
    "how", "why", "all", "any", "each", "some", "more", "most", "very", "just", "also", "make", "made",
    "create", "build", "prepare", "make", "slides", "slide", "presentation", "deck", "please", "help",
}

PURPOSE_SYNONYMS: dict[str, list[str]] = {
    "pitch": ["pitch", "gọi vốn", "investor", "seed", "nhà đầu tư", "startup", "sales", "bán hàng"],
    "persuade": ["thuyết phục", "persuade", "pitch", "gọi vốn", "ra mắt", "sales", "keynote", "launch"],
    "defend": ["bảo vệ", "defense", "đồ án", "khóa luận", "luận văn", "thesis", "dissertation", "phản biện", "hội đồng"],
    "seminar": ["seminar", "hội nghị", "conference", "academic", "paper", "nghiên cứu", "research"],
    "paper": ["paper", "học thuật", "academic", "công thức", "latex", "beamer", "nghiên cứu"],
    "report": ["báo cáo", "report", "tiến độ", "progress", "kpi", "tài chính", "quarterly", "qbr", "hội đồng"],
    "propose": ["đề xuất", "proposal", "ringi", "稟議", "phê duyệt", "approval", "kế hoạch"],
    "ringi": ["ringi", "稟議", "ringi", "ho-ren-so", "horenso", "nhật", "japan", "sier"],
    "analyze": ["phân tích", "analyze", "analysis", "chiến lược", "strategy", "mece", "đối thủ", "thị trường", "kpi"],
    "advise": ["tư vấn", "consulting", "strategy", "khuyến nghị", "đề xuất", "chiến lược"],
    "strategy": ["chiến lược", "strategy", "mece", "thâm nhập", "market entry", "cạnh tranh"],
    "architect": ["kiến trúc", "architecture", "microservices", "hệ thống", "system design", "api", "cloud", "roadmap"],
    "review": ["đánh giá", "review", "kiểm tra", "báo cáo", "kpi", "technical design review", "architecture review"],
    "teach": ["đào tạo", "workshop", "training", "giảng", "hướng dẫn", "tutorial", "onboarding", "bài giảng"],
    "train": ["đào tạo", "tập huấn", "training", "workshop", "bootcamp", "kỹ năng"],
    "onboarding": ["onboarding", "nhân viên mới", "hội nhập", "từng bước", "quy trình"],
    "announce": ["ra mắt", "launch", "công bố", "announce", "campaign", "chiến dịch"],
    "story": ["câu chuyện", "story", "storytelling", "thương hiệu", "brand", "editorial", "kể chuyện"],
}

CONCISE_CUES = [
    "ít chữ", "tối giản", "minimal", "minimalist", "keynote", "10/20/30", "zen", "1 ý/slide",
    "25 từ", "concise", "less text", "short slides", "sân khấu", "ted", "apple keynote",
]
DENSE_CUES = [
    "bảng dày", "nhiều bảng", "chi tiết", "đầy đủ", "phụ lục", "dense", "detailed", "appendix",
    "ringi", "稟議", "read-deck", "báo cáo đầy đủ", "nhiều số liệu", "data-dense", "nhiều chỉ số",
    "phân tích sâu", "tài liệu kỹ thuật", "hồ sơ năng lực", "kpi dashboard", "tài chính",
]

VI_CHAR_RE = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)
JA_CHAR_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9faf]")
NUM_RE = re.compile(r"(?<![A-Za-z0-9_])([+-]?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|[+-]?\d+(?:[.,]\d+)?)(?![A-Za-z0-9_])")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _strip_accents(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    return re.sub(r"\s+", " ", s).strip().lower()


def _term_in_text(term: str, norm_text: str, ascii_text: str) -> bool:
    """Match a term against normalized text (accent-preserving) and accent-stripped text.

    Short ASCII terms (<=3 chars) require word boundaries to avoid matching inside other words.
    """
    t = _norm_text(term)
    if not t:
        return False
    if JA_CHAR_RE.search(t):
        return t in norm_text
    ta = _strip_accents(t)
    candidates = (norm_text, ascii_text)
    if len(ta) <= 3:
        pat = re.compile(rf"(?<![a-z0-9]){re.escape(ta)}(?![a-z0-9])")
        return any(pat.search(txt) for txt in candidates)
    return any(ta in txt for txt in candidates)


def _tokenize(s: str) -> list[str]:
    asc = _strip_accents(s)
    toks = re.findall(r"[a-z0-9#+]+", asc)
    return [t for t in toks if (len(t) >= 2 or t.isdigit()) and t not in STOPWORDS]


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_archetypes(path: Path | None = None) -> list[dict[str, Any]]:
    p = path or DEFAULT_ARCHETYPES_PATH
    data = _load_yaml(p)
    if isinstance(data, list):
        return data
    return list(data.get("archetypes") or [])


def load_registry(path: Path | None = None) -> dict[str, Any]:
    return _load_yaml(path or DEFAULT_REGISTRY_PATH)


def _thresholds(registry: dict[str, Any] | None = None) -> dict[str, float]:
    reg = registry if registry is not None else load_registry()
    tr = reg.get("template_routing") or {}
    return {
        "auto_select_threshold": float(tr.get("auto_select_threshold", DEFAULT_THRESHOLDS["auto_select_threshold"])),
        "auto_select_min_margin": float(tr.get("auto_select_min_margin", DEFAULT_THRESHOLDS["auto_select_min_margin"])),
        "disambiguate_threshold": float(tr.get("disambiguate_threshold", DEFAULT_THRESHOLDS["disambiguate_threshold"])),
    }


def _extract_slide_spec_text(slide_spec: dict[str, Any] | None) -> tuple[str, list[dict[str, Any]]]:
    if not isinstance(slide_spec, dict):
        return "", []
    parts: list[str] = []
    meta = slide_spec.get("meta") or {}
    for k in ("title", "subtitle", "organization", "presenter"):
        if meta.get(k):
            parts.append(str(meta[k]))
    slides = slide_spec.get("slides") or []
    for sl in slides:
        if not isinstance(sl, dict):
            continue
        for k in ("section", "title", "subtitle", "callout", "source_citation", "speaker_notes"):
            if sl.get(k):
                parts.append(str(sl[k]))
        for b in sl.get("bullets") or []:
            parts.append(str(b))
        hm = sl.get("hero_metric")
        if isinstance(hm, dict):
            parts.extend(str(hm.get(k, "")) for k in ("value", "label") if hm.get(k))
        tbl = sl.get("table")
        if isinstance(tbl, dict):
            parts.extend(str(h) for h in (tbl.get("headers") or []))
            for row in tbl.get("rows") or []:
                parts.extend(str(c) for c in row)
        ch = sl.get("chart")
        if isinstance(ch, dict):
            parts.extend(str(x) for x in (ch.get("labels") or ch.get("categories") or []))
            parts.extend(str(x) for x in (ch.get("values") or []))
    return " ".join(parts), slides


def _detect_language(text: str, explicit: str | None) -> str:
    if explicit and explicit.lower() in {"vi", "en", "ja", "multi"}:
        return explicit.lower()
    if not text.strip():
        return "vi"
    ja_hits = len(JA_CHAR_RE.findall(text))
    vi_hits = len(VI_CHAR_RE.findall(text))
    words = len(text.split())
    norm = _norm_text(text)
    if ja_hits >= 4 and vi_hits < max(2, words * 0.03):
        return "ja"
    if vi_hits >= 3 or re.search(r"\b(bao cao|cua|cho|trinh bay|thuyet trinh|du an|khach hang|goi von)\b", _strip_accents(text)):
        return "vi"
    en_cues = len(re.findall(r"\b(the|and|for|with|from|presentation|pitch|deck|architecture|report|strategy|workshop)\b", norm))
    if en_cues >= 2 or (words >= 4 and vi_hits == 0):
        return "en"
    return "vi"


def _detect_surface_mode(text: str) -> str:
    norm = _norm_text(text)
    asc = _strip_accents(norm)
    if re.search(r"\b(nền tối|nen toi|dark mode|dark theme|dark canvas|nền đen)\b", norm) or "dark mode" in asc:
        return "dark"
    if re.search(r"\b(nền sáng|nen sang|nền trắng|nen trang|light mode|light theme|white background)\b", norm) or "light mode" in asc:
        return "light"
    if re.search(r"\b(mixed|kết hợp nền|cover tối nội dung sáng)\b", norm):
        return "mixed"
    if re.search(r"\b(dark|tối)\b", norm):
        return "dark"
    return "unknown"


def _detect_density(text: str, slide_spec: dict[str, Any] | None, slides: list[dict[str, Any]]) -> str:
    norm = _norm_text(text)
    asc = _strip_accents(norm)
    concise_hit = sum(1 for c in CONCISE_CUES if _term_in_text(c, norm, asc))
    dense_hit = sum(1 for c in DENSE_CUES if _term_in_text(c, norm, asc))

    avg_words: float | None = None
    visual_density = 0
    if slides:
        total_words = 0
        for sl in slides:
            txt = " ".join(
                str(x)
                for x in (
                    [sl.get("title", ""), sl.get("subtitle", ""), sl.get("callout", "")]
                    + list(sl.get("bullets") or [])
                )
            )
            total_words += len(txt.split())
            if sl.get("table") or sl.get("chart") or sl.get("hero_metric"):
                visual_density += 1
        avg_words = total_words / max(1, len(slides))

    if concise_hit > dense_hit and concise_hit >= 1:
        return "concise"
    if dense_hit > concise_hit and dense_hit >= 1:
        return "dense"
    if avg_words is not None:
        if avg_words <= 28 and visual_density == 0:
            return "concise"
        if avg_words >= 85 or visual_density >= max(2, len(slides) // 3):
            return "dense"
    if visual_density >= 2 or len(slides) >= 14:
        return "dense"
    return "balanced"


def _detect_visual_needs(text: str, slide_spec: dict[str, Any] | None, slides: list[dict[str, Any]]) -> list[str]:
    norm = _norm_text(text)
    asc = _strip_accents(norm)
    needs: list[str] = []

    chart_cues = ["biểu đồ", "chart", "kpi", "doanh thu", "tăng trưởng", "số liệu", "percent", "%", "scatter", "heatmap", "bar chart", "line chart"]
    if any(_term_in_text(c, norm, asc) for c in chart_cues):
        needs.append("chart")

    diagram_cues = ["sơ đồ", "diagram", "mermaid", "flowchart", "kiến trúc", "architecture", "luồng dữ liệu", "roadmap", "pipeline", "funnel", "flywheel", "ma trận", "matrix", "hệ thống", "quy trình"]
    if any(_term_in_text(c, norm, asc) for c in diagram_cues):
        needs.append("diagram")

    table_cues = ["bảng", "table", "excel", "csv", "sheet", "so sánh", "ma trận so sánh"]
    if any(_term_in_text(c, norm, asc) for c in table_cues):
        needs.append("table")

    math_cues = ["latex", "công thức", "phương trình", "equation", "toán", "thực nghiệm", "math"]
    if any(_term_in_text(c, norm, asc) for c in math_cues):
        needs.append("math")

    image_cues = ["hình ảnh", "ảnh", "image", "photo", "mockup", "portfolio", "lookbook", "screenshot"]
    if any(_term_in_text(c, norm, asc) for c in image_cues):
        needs.append("images")

    if slides:
        if any(sl.get("chart") or sl.get("layout", "").startswith("diagram_") for sl in slides) and "chart" not in needs:
            needs.append("chart")
        if any(str(sl.get("layout", "")).startswith("diagram_") or sl.get("flowchart") for sl in slides) and "diagram" not in needs:
            needs.append("diagram")
        if any(sl.get("table") for sl in slides) and "table" not in needs:
            needs.append("table")
        if any(sl.get("math_latex") or sl.get("math_png_path") for sl in slides) and "math" not in needs:
            needs.append("math")
        if any(sl.get("images") for sl in slides) and "images" not in needs:
            needs.append("images")
    return needs


def _detect_purposes_and_audience(text: str, archetypes: list[dict[str, Any]], explicit_purpose: str, explicit_audience: str) -> tuple[list[str], list[str]]:
    norm = _norm_text(text)
    asc = _strip_accents(norm)
    purposes: list[str] = []
    if explicit_purpose:
        purposes.append(explicit_purpose.strip().lower())

    purpose_counts: Counter[str] = Counter()
    for p_name, cues in PURPOSE_SYNONYMS.items():
        for cue in cues:
            if _term_in_text(cue, norm, asc):
                purpose_counts[p_name] += 1
    for p_name, cnt in purpose_counts.most_common(5):
        if cnt >= 1 and p_name not in purposes:
            purposes.append(p_name)

    audience: list[str] = []
    if explicit_audience:
        audience.append(explicit_audience.strip().lower())
    asc_aud = _strip_accents(explicit_audience or "")
    for arch in archetypes:
        for sig in arch.get("audience_signals") or []:
            if _term_in_text(str(sig), norm, asc) or (asc_aud and _term_in_text(str(sig), _norm_text(explicit_audience), asc_aud)):
                s = str(sig).strip().lower()
                if s not in audience:
                    audience.append(s)
    return purposes[:6], audience[:8]


def _score_archetype_terms(text: str, archetype: dict[str, Any]) -> tuple[float, list[str], dict[str, int]]:
    """Return raw term score in [0, 1], matched terms, and counts by weight tier."""
    norm = _norm_text(text)
    asc = _strip_accents(norm)
    terms = archetype.get("match_terms") or {}
    weights = {"high": 0.42, "medium": 0.26, "low": 0.14}
    raw = 0.0
    matched: list[str] = []
    counts = {"high": 0, "medium": 0, "low": 0}
    for tier in ("high", "medium", "low"):
        for term in terms.get(tier) or []:
            if _term_in_text(str(term), norm, asc):
                # Avoid double-counting near-duplicate substrings already matched in higher tier
                t_as = _strip_accents(str(term))
                if any(t_as == _strip_accents(m) or t_as in _strip_accents(m) for m in matched):
                    continue
                counts[tier] += 1
                matched.append(str(term))
                raw += weights[tier]
    return min(1.0, raw), matched, counts


def _density_compatibility(profile_density: str, archetype_density: str) -> float:
    pd = (profile_density or "balanced").lower()
    ad = (archetype_density or "balanced").lower()
    if pd == ad:
        return 1.0
    if pd == "balanced" or ad == "balanced":
        return 0.7
    if {pd, ad} == {"concise", "dense"}:
        return 0.15
    return 0.55


def profile_content(
    brief: str = "",
    source_text: str = "",
    slide_spec: dict[str, Any] | None = None,
    language: str | None = None,
    audience: str = "",
    purpose: str = "",
    style_hint: str = "",
    archetypes: list[dict[str, Any]] | None = None,
    brand_kit_id: str | None = None,
    template_source: str = "auto",
) -> dict[str, Any]:
    """Build a structured content profile from user brief, source text, and/or slide_spec."""
    arches = archetypes if archetypes is not None else load_archetypes()
    spec_text, slides = _extract_slide_spec_text(slide_spec)

    parts = [p for p in (brief, source_text, style_hint, spec_text) if p and str(p).strip()]
    full_text = "\n".join(str(p) for p in parts).strip()

    detected_lang = _detect_language(full_text, language)
    density = _detect_density(full_text, slide_spec, slides)
    visual_needs = _detect_visual_needs(full_text, slide_spec, slides)
    purposes, audience_signals = _detect_purposes_and_audience(full_text, arches, purpose, audience)
    surface_hint = _detect_surface_mode(full_text)
    if isinstance(slide_spec, dict):
        tmpl = slide_spec.get("template") or {}
        if tmpl.get("surface_mode") and tmpl.get("surface_mode") not in {"unknown", "ask"}:
            surface_hint = str(tmpl["surface_mode"])
        if not brand_kit_id and tmpl.get("brand_kit_id"):
            brand_kit_id = str(tmpl["brand_kit_id"])

    tokens = _tokenize(full_text)
    topic_keywords = [w for w, _ in Counter(tokens).most_common(14)]

    archetype_hints: dict[str, dict[str, Any]] = {}
    top_archetypes: list[dict[str, Any]] = []
    for arch in arches:
        aid = str(arch.get("id") or "")
        if not aid:
            continue
        raw, matched, counts = _score_archetype_terms(full_text, arch)
        is_generic = bool(arch.get("generic_fallback"))
        # Do not let generic fallback inflate archive hints unless explicit generic keywords hit
        effective_raw = raw if not is_generic else raw * 0.8
        archetype_hints[aid] = {
            "raw_term_score": round(effective_raw, 4),
            "matched_terms": matched[:10],
            "tier_counts": counts,
            "generic_fallback": is_generic,
        }
        if not is_generic and effective_raw > 0:
            top_archetypes.append({
                "id": aid,
                "raw_term_score": effective_raw,
                "matched_terms": matched,
                "domains": arch.get("domains") or [],
                "purposes": arch.get("purposes") or [],
            })

    top_archetypes.sort(key=lambda x: x["raw_term_score"], reverse=True)

    top_raw = float(top_archetypes[0]["raw_term_score"]) if top_archetypes else 0.0
    strong_cutoff = max(0.35, top_raw * 0.55) if top_raw > 0 else 0.0
    strong_archetypes = (
        [item for item in top_archetypes if float(item.get("raw_term_score") or 0.0) >= strong_cutoff]
        if top_raw > 0 else []
    )

    domains: list[str] = []
    for item in strong_archetypes:
        for d in item.get("domains") or []:
            if d not in domains:
                domains.append(d)
    # Reflect purposes from the strongest matched archetype(s) only
    for item in strong_archetypes[:1]:
        for p in item.get("purposes") or []:
            if p not in purposes:
                purposes.append(p)

    # Build Canva search queries from strong archetypes + fallback generic queries
    queries: list[str] = []
    for item in strong_archetypes[:2]:
        arch = next((a for a in arches if a.get("id") == item["id"]), None)
        if arch:
            for q in arch.get("canva_search_queries") or []:
                qs = str(q).strip()
                if qs and qs not in queries:
                    queries.append(qs)
    if not queries:
        for q in ("presentation deck", "business presentation", "structured slides"):
            if q not in queries:
                queries.append(q)

    profile: dict[str, Any] = {
        "version": "1.0",
        "generated_at": _now_iso(),
        "language": detected_lang,
        "brief_excerpt": full_text[:400],
        "char_count": len(full_text),
        "slide_count": len(slides),
        "density": density,
        "visual_needs": visual_needs,
        "purposes": purposes,
        "domains": domains[:8],
        "audience": audience_signals,
        "tone": (top_archetypes[0]["id"] if top_archetypes else "neutral"),
        "surface_mode_hint": surface_hint,
        "topic_keywords": topic_keywords,
        "canva_search_queries": queries[:6],
        "needs_brand_kit": bool(brand_kit_id),
        "brand_kit_id": brand_kit_id,
        "template_source": template_source or "auto",
        "archetype_hints": archetype_hints,
    }
    return profile


def _profile_alignment_bonus(
    profile: dict[str, Any],
    archetype: dict[str, Any],
    registry_packs: dict[str, Any] | None = None,
) -> tuple[float, list[str]]:
    bonus = 0.0
    reasons: list[str] = []
    lang = str(profile.get("language") or "vi").lower()
    mapped_style = str(archetype.get("mapped_style_id") or "")

    # Language compatibility with style pack or archetype
    pack = (registry_packs or {}).get(mapped_style)
    if pack:
        if lang in [str(x).lower() for x in (pack.get("languages") or [])]:
            bonus += 0.08
            reasons.append(f"language={lang} compatible with {mapped_style} (+0.08)")
        else:
            bonus -= 0.10
            reasons.append(f"language={lang} not in {mapped_style} languages (-0.10)")
    else:
        # Extended local styles (e.g. consulting-mbb) support vi/en
        if lang in {"vi", "en"}:
            bonus += 0.06
            reasons.append(f"language={lang} compatible with {mapped_style} (+0.06)")

    # Density compatibility
    dens = _density_compatibility(str(profile.get("density") or "balanced"), str(archetype.get("density") or "balanced"))
    if dens >= 0.99:
        bonus += 0.07
        reasons.append(f"density={profile.get('density')} matches archetype (+0.07)")
    elif dens >= 0.65:
        bonus += 0.03
        reasons.append(f"density={profile.get('density')} acceptable (+0.03)")
    else:
        bonus -= 0.08
        reasons.append(f"density={profile.get('density')} conflicts with {archetype.get('density')} (-0.08)")

    # Visual affinity overlap
    v_needs = set(profile.get("visual_needs") or [])
    v_aff = set(archetype.get("visual_affinity") or [])
    overlap = v_needs & v_aff
    if overlap:
        bonus += min(0.08, 0.04 * len(overlap))
        reasons.append(f"visual overlap={sorted(overlap)} (+{min(0.08, 0.04 * len(overlap)):.2f})")

    # Purpose alignment
    prof_purposes = {str(p).lower() for p in (profile.get("purposes") or [])}
    arch_purposes = {str(p).lower() for p in (archetype.get("purposes") or [])}
    if prof_purposes & arch_purposes:
        bonus += 0.07
        reasons.append(f"purpose match={sorted(prof_purposes & arch_purposes)} (+0.07)")

    # Audience alignment
    prof_aud = {str(a).lower() for a in (profile.get("audience") or [])}
    arch_aud = {str(a).lower() for a in (archetype.get("audience_signals") or [])}
    if prof_aud & arch_aud:
        bonus += 0.07
        reasons.append(f"audience match={sorted(prof_aud & arch_aud)} (+0.07)")

    # Explicit surface preference hint (small bonus)
    pref = str(profile.get("surface_mode_hint") or "unknown").lower()
    arch_surf = str(archetype.get("surface_mode_preference") or "").lower()
    if pref in {"light", "dark", "mixed"}:
        if pref in arch_surf:
            bonus += 0.04
            reasons.append(f"surface_mode={pref} aligns (+0.04)")
        elif arch_surf and pref not in arch_surf:
            bonus -= 0.04
            reasons.append(f"surface_mode={pref} differs from {arch_surf} (-0.04)")

    return round(bonus, 4), reasons


def match_local(
    profile: dict[str, Any],
    archetypes: list[dict[str, Any]] | None = None,
    registry: dict[str, Any] | None = None,
    allow_generic_fallback: bool = False,
) -> dict[str, Any]:
    """Score local archetypes against a content profile and decide SELECTED / DISAMBIGUATE / NO_MATCH."""
    arches = archetypes if archetypes is not None else load_archetypes()
    reg = registry if registry is not None else load_registry()
    th = _thresholds(reg)
    packs = ((reg.get("styles") or {}).get("slide") or {}).get("packs") or {}

    brief_text = " ".join(
        str(x)
        for x in (
            profile.get("brief_excerpt", ""),
            " ".join(profile.get("topic_keywords") or []),
            " ".join(profile.get("domains") or []),
            " ".join(profile.get("purposes") or []),
            " ".join(profile.get("audience") or []),
        )
        if x
    )
    # Prefer exact archetype_hints computed from original text if available; also re-check brief_text
    hints = profile.get("archetype_hints") or {}

    scored: list[dict[str, Any]] = []
    for arch in arches:
        aid = str(arch.get("id") or "")
        if not aid:
            continue
        is_generic = bool(arch.get("generic_fallback"))
        hint = hints.get(aid) or {}
        raw_terms = float(hint.get("raw_term_score", 0.0))
        matched_terms = list(hint.get("matched_terms") or [])

        # Fallback scan on brief/topic keywords if hint wasn't populated for this archetype
        if not matched_terms and brief_text:
            raw2, matched2, _ = _score_archetype_terms(brief_text, arch)
            if matched2 and (raw2 > raw_terms):
                raw_terms = raw2 if not is_generic else raw2 * 0.8
                matched_terms = matched2

        bonus, align_reasons = _profile_alignment_bonus(profile, arch, packs)
        reasons: list[str] = []
        if matched_terms:
            reasons.append(f"matched_terms={matched_terms[:6]}")
        reasons.extend(align_reasons)

        if raw_terms <= 0.0:
            # No domain/content terms matched: cap score so generic/shared traits cannot force a template
            score = min(0.25, max(0.0, 0.20 + bonus * 0.3))
            reasons.append("no domain match terms (capped <= 0.25)")
        else:
            score = max(0.0, min(1.0, raw_terms + bonus))
        score = round(score, 4)

        scored.append({
            "source": "local_archetype",
            "id": aid,
            "archetype_id": aid,
            "name": arch.get("display_name") or aid,
            "mapped_style_id": arch.get("mapped_style_id") or aid,
            "score": score,
            "dataset_ready": None,
            "reasons": reasons,
            "action": "local-render",
            "generic_fallback": is_generic,
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    non_generic = [s for s in scored if not s.get("generic_fallback")]
    top1 = non_generic[0] if non_generic else scored[0]
    top2 = non_generic[1] if len(non_generic) > 1 else {"score": 0.0, "id": None}
    margin = round(float(top1["score"]) - float(top2["score"]), 4)

    for idx, cand in enumerate(scored[:5]):
        cand["margin_vs_top"] = round(float(top1["score"]) - float(cand["score"]), 4) if idx > 0 else 0.0

    status = "NO_MATCH"
    recommended_action = "none"
    selected = None
    candidates = [c for c in scored if c["score"] >= 0.15][:3]
    if not candidates:
        candidates = scored[:3]

    auto_thresh = th["auto_select_threshold"]
    min_margin = th["auto_select_min_margin"]
    disamb_thresh = th["disambiguate_threshold"]

    if top1["score"] >= auto_thresh and margin >= min_margin:
        status = "SELECTED"
        recommended_action = "local-render"
        selected = top1
    elif top1["score"] >= disamb_thresh:
        status = "DISAMBIGUATE"
        recommended_action = "disambiguate"
    else:
        generic = next((s for s in scored if s.get("generic_fallback")), None)
        if allow_generic_fallback and generic is not None:
            status = "SELECTED"
            recommended_action = "local-render"
            generic = dict(generic)
            generic["fallback_used"] = True
            generic["reasons"] = list(generic.get("reasons") or []) + ["explicit generic fallback requested"]
            selected = generic
            candidates = [generic] + [c for c in non_generic[:2] if c["score"] > 0]
        else:
            status = "NO_MATCH"
            recommended_action = "none"

    result: dict[str, Any] = {
        "status": status,
        "resolved_mode": "GUARD",
        "strategy": "local",
        "selected_source": selected["source"] if selected else None,
        "selected_id": selected["id"] if selected else None,
        "selected_name": selected["name"] if selected else None,
        "archetype_id": selected["archetype_id"] if selected else (top1["archetype_id"] if status == "DISAMBIGUATE" else None),
        "mapped_style_id": selected["mapped_style_id"] if selected else None,
        "match_score": round(float(selected["score"]), 4) if selected else float(top1["score"]),
        "margin": margin,
        "reasons": list(selected["reasons"]) if selected else [f"top_candidate={top1['id']} score={top1['score']}"],
        "recommended_action": recommended_action,
        "fallback_used": bool(selected.get("fallback_used")) if selected else False,
        "candidates": candidates,
        "content_profile_summary": {
            "language": profile.get("language"),
            "density": profile.get("density"),
            "purposes": profile.get("purposes"),
            "domains": profile.get("domains"),
            "audience": profile.get("audience"),
            "visual_needs": profile.get("visual_needs"),
            "top_archetype_hints": [
                {"id": k, "raw_term_score": v.get("raw_term_score")}
                for k, v in sorted((hints.items() if isinstance(hints, dict) else []), key=lambda kv: kv[1].get("raw_term_score", 0), reverse=True)[:3]
            ],
        },
        "canva_hints": {
            "search_queries": list(profile.get("canva_search_queries") or []),
            "needs_brand_kit": bool(profile.get("needs_brand_kit")),
            "tool_sequence": list((reg.get("template_routing") or {}).get("canva_tool_sequence") or []),
        },
    }
    if status == "DISAMBIGUATE":
        result["clarification_questions"] = [
            {
                "id": "Q_TEMPLATE",
                "stage": "template_selection",
                "field": "template_selection",
                "blocking": True,
                "question": "Nội dung chưa đủ rõ để tự chốt một template duy nhất — bạn chọn một phong cách/archetype phù hợp:",
                "options": [f"{c['name']} ({c['id']}, score={c['score']:.2f})" for c in candidates[:3]],
            }
        ]
    return result


def _extract_canva_items(payload: Any) -> list[dict[str, Any]]:
    """Extract items from various Canva MCP response shapes (list or nested dict)."""
    if not payload:
        return []
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("brand_templates", "designs", "templates", "items", "results", "datasets", "brand_kits"):
            val = payload.get(key)
            if isinstance(val, list):
                return [x for x in val if isinstance(x, dict)]
        data = payload.get("data")
        if isinstance(data, (list, dict)):
            nested = _extract_canva_items(data)
            if nested:
                return nested
    return []


def _normalize_canva_candidate(raw: dict[str, Any], source: str) -> dict[str, Any]:
    cid = raw.get("id") or raw.get("brand_template_id") or raw.get("design_id") or raw.get("template_id") or raw.get("brand_kit_id")
    name = raw.get("title") or raw.get("name") or raw.get("label") or str(cid or "Untitled")
    desc = raw.get("description") or raw.get("summary") or raw.get("snippet") or ""
    tags = raw.get("tags") or []
    if isinstance(tags, list) and tags:
        desc = f"{desc} {' '.join(str(t) for t in tags)}".strip()

    fields_raw = raw.get("fields") or raw.get("data_fields") or []
    if isinstance(fields_raw, dict):
        field_names = list(fields_raw.keys())
    elif isinstance(fields_raw, list):
        field_names = [
            str(f.get("name") or f.get("id") or f) if isinstance(f, dict) else str(f)
            for f in fields_raw
        ]
    else:
        field_names = []

    dataset_ready: bool | None = None
    ds = raw.get("dataset")
    if ds == "non_empty" or raw.get("has_data_fields") is True:
        dataset_ready = True
    elif ds == "empty" or raw.get("has_data_fields") is False or (isinstance(fields_raw, list) and len(fields_raw) == 0 and "fields" in raw):
        dataset_ready = False
    elif field_names:
        dataset_ready = True
    elif source == "canva_brand_template" and ds == "any":
        dataset_ready = None

    return {
        "source": source,
        "id": str(cid) if cid is not None else None,
        "name": str(name),
        "description": str(desc),
        "tags": [str(t) for t in tags] if isinstance(tags, list) else [],
        "design_type": str(raw.get("design_type") or raw.get("type") or ""),
        "dataset": str(ds) if ds is not None else None,
        "dataset_ready": dataset_ready,
        "dataset_field_names": field_names,
        "brand_kit_id": str(raw["brand_kit_id"]) if raw.get("brand_kit_id") else None,
        "raw_text": _norm_text(" ".join([str(name), str(desc), " ".join(field_names), str(raw.get("design_type") or "")])),
    }


def rank_canva_candidates(
    profile: dict[str, Any],
    brand_templates: Any = None,
    designs: Any = None,
    brand_kits: Any = None,
    registry: dict[str, Any] | None = None,
    content_profile_ref: str = ".anti-slop/content_profile.json",
) -> dict[str, Any]:
    """Score Canva Brand Templates and Designs against a content profile."""
    reg = registry if registry is not None else load_registry()
    th = _thresholds(reg)

    candidates: list[dict[str, Any]] = []
    for raw in _extract_canva_items(brand_templates):
        candidates.append(_normalize_canva_candidate(raw, "canva_brand_template"))
    for raw in _extract_canva_items(designs):
        candidates.append(_normalize_canva_candidate(raw, "canva_design"))

    kit_ids: set[str] = set()
    for bk in _extract_canva_items(brand_kits):
        bid = bk.get("id") or bk.get("brand_kit_id")
        if bid:
            kit_ids.add(str(bid).lower())

    prof_keywords = set(_tokenize(" ".join(str(x) for x in (profile.get("topic_keywords") or []))))
    prof_purposes = [str(p).lower() for p in (profile.get("purposes") or [])]
    prof_domains = [str(d).lower() for d in (profile.get("domains") or [])]
    prof_aud = [str(a).lower() for a in (profile.get("audience") or [])]
    prof_queries = [str(q) for q in (profile.get("canva_search_queries") or [])]
    prof_density = str(profile.get("density") or "balanced").lower()
    prof_lang = str(profile.get("language") or "vi").lower()
    prof_kit = str(profile.get("brand_kit_id") or "").lower()

    query_tokens = {q: set(_tokenize(q)) for q in prof_queries}

    scored: list[dict[str, Any]] = []
    for cand in candidates:
        ctext = cand["raw_text"]
        ctokens = set(_tokenize(ctext))

        # 1. semantic_overlap (0.30)
        kw_overlap = len(prof_keywords & ctokens) / max(1, min(len(prof_keywords), 8)) if prof_keywords else 0.0
        query_overlap = 0.0
        for q, qtoks in query_tokens.items():
            if not qtoks:
                continue
            ov = len(qtoks & ctokens) / len(qtoks)
            query_overlap = max(query_overlap, ov)
        dom_hit = 0.0
        if prof_domains:
            dom_txt = _norm_text(" ".join(prof_domains).replace("_", " "))
            dom_toks = set(_tokenize(dom_txt))
            if dom_toks:
                dom_hit = len(dom_toks & ctokens) / len(dom_toks)
        semantic = min(1.0, 0.55 * max(kw_overlap, query_overlap) + 0.30 * query_overlap + 0.15 * dom_hit)
        if not ctext.strip():
            semantic = 0.25

        # 2. purpose_audience (0.20): high-signal domain/query/audience cues outweigh generic purpose words
        high_cue_pool: list[str] = []
        for d in prof_domains:
            high_cue_pool.extend(_tokenize(d.replace("_", " ")))
        for q in prof_queries[:2]:
            high_cue_pool.extend(_tokenize(q))
        for aud in prof_aud:
            high_cue_pool.extend(t for t in _tokenize(aud) if len(t) >= 4)
        high_cues = list(dict.fromkeys(c for c in high_cue_pool if len(c) >= 4))

        low_cue_pool: list[str] = []
        for p in prof_purposes:
            low_cue_pool.extend(PURPOSE_SYNONYMS.get(p, [p]))
        low_cues = list(dict.fromkeys(c for c in low_cue_pool if c and len(c) >= 4))

        ctext_asc = _strip_accents(ctext)
        high_hits = sum(1 for cue in high_cues if _term_in_text(cue, ctext, ctext_asc))
        low_hits = sum(1 for cue in low_cues if _term_in_text(cue, ctext, ctext_asc))
        if ctext.strip():
            purpose_audience = min(1.0, 0.25 + 0.25 * min(3, high_hits) + 0.08 * min(3, low_hits))
        else:
            purpose_audience = 0.50

        # 3. density_structure (0.15)
        concise_words = ("minimal", "keynote", "pitch", "clean", "bold", "zen", "concise")
        dense_words = ("dense", "detailed", "dashboard", "financial", "kpi", "enterprise", "ringi", "appendix", "report")
        has_concise = any(_term_in_text(w, ctext, _strip_accents(ctext)) for w in concise_words)
        has_dense = any(_term_in_text(w, ctext, _strip_accents(ctext)) for w in dense_words)
        if prof_density == "concise":
            density_struct = 0.92 if has_concise else (0.45 if has_dense else 0.65)
        elif prof_density == "dense":
            density_struct = 0.92 if has_dense else (0.50 if has_concise else 0.68)
        else:
            density_struct = 0.75 if (has_concise or has_dense) else 0.65
        if cand["dataset_field_names"]:
            # More fields suggest structured fillable templates
            fcount = len(cand["dataset_field_names"])
            if prof_density == "dense" and fcount >= 4:
                density_struct = min(1.0, density_struct + 0.08)
            elif prof_density == "concise" and fcount <= 6:
                density_struct = min(1.0, density_struct + 0.05)

        # 4. capability_readiness (0.15)
        if cand["dataset_ready"] is True:
            readiness = 1.0
        elif cand["dataset_ready"] is False:
            readiness = 0.40
        else:
            readiness = 0.65

        # 5. language_locale (0.10)
        c_has_ja = bool(JA_CHAR_RE.search(ctext))
        c_has_vi = bool(VI_CHAR_RE.search(ctext))
        if prof_lang == "ja":
            lang_score = 0.95 if c_has_ja else 0.55
        elif prof_lang == "vi":
            lang_score = 0.90 if c_has_vi else 0.65
        else:
            lang_score = 0.75 if not c_has_ja else 0.60

        # 6. brand_fit (0.10)
        cand_kit = (cand.get("brand_kit_id") or "").lower()
        if prof_kit:
            brand_fit = 1.0 if (cand_kit == prof_kit or (cand_kit and cand_kit in kit_ids)) else 0.25
        else:
            brand_fit = 0.60

        total = round(
            0.30 * semantic
            + 0.20 * purpose_audience
            + 0.15 * density_struct
            + 0.15 * readiness
            + 0.10 * lang_score
            + 0.10 * brand_fit,
            4,
        )
        total = max(0.0, min(1.0, total))

        if cand["source"] == "canva_brand_template":
            action = "autofill-design" if cand["dataset_ready"] is True else "create-design-from-brand-template"
        else:
            action = "create-design"

        reasons = [
            f"semantic={semantic:.2f}",
            f"purpose_audience={purpose_audience:.2f}",
            f"density={density_struct:.2f}",
            f"readiness={readiness:.2f} (dataset_ready={cand['dataset_ready']})",
            f"language={lang_score:.2f}",
            f"brand_fit={brand_fit:.2f}",
        ]
        scored.append({
            "source": cand["source"],
            "id": cand["id"],
            "name": cand["name"],
            "archetype_id": None,
            "mapped_style_id": None,
            "score": total,
            "dataset_ready": cand["dataset_ready"],
            "reasons": reasons,
            "action": action,
            "brand_kit_id": cand["brand_kit_id"],
        })

    scored.sort(key=lambda x: x["score"], reverse=True)

    canva_hints = {
        "search_queries": prof_queries,
        "needs_brand_kit": bool(profile.get("needs_brand_kit")),
        "mcp_server_url": str((reg.get("template_routing") or {}).get("canva_mcp_server_url") or "https://mcp.canva.com/mcp"),
        "tool_sequence": list((reg.get("template_routing") or {}).get("canva_tool_sequence") or []),
    }

    if not scored:
        return {
            "status": "NO_MATCH",
            "resolved_mode": "GUARD",
            "strategy": "canva_first",
            "selected_source": None,
            "selected_id": None,
            "selected_name": None,
            "archetype_id": None,
            "mapped_style_id": None,
            "match_score": 0.0,
            "margin": 0.0,
            "reasons": ["No Canva Brand Templates or Designs supplied; use create-design with outline + references."],
            "recommended_action": "create-design",
            "fallback_used": False,
            "candidates": [],
            "content_profile_ref": content_profile_ref,
            "canva_hints": canva_hints,
        }

    top1 = scored[0]
    top2 = scored[1] if len(scored) > 1 else {"score": 0.0}
    margin = round(float(top1["score"]) - float(top2["score"]), 4)
    for idx, c in enumerate(scored):
        c["margin_vs_top"] = round(float(top1["score"]) - float(c["score"]), 4) if idx > 0 else 0.0

    auto_thresh = th["auto_select_threshold"]
    min_margin = th["auto_select_min_margin"]
    disamb_thresh = th["disambiguate_threshold"]

    if top1["score"] >= auto_thresh and margin >= min_margin:
        return {
            "status": "SELECTED",
            "resolved_mode": "GUARD",
            "strategy": "canva_first",
            "selected_source": top1["source"],
            "selected_id": top1["id"],
            "selected_name": top1["name"],
            "archetype_id": None,
            "mapped_style_id": None,
            "match_score": top1["score"],
            "margin": margin,
            "reasons": top1["reasons"],
            "recommended_action": top1["action"],
            "fallback_used": False,
            "candidates": scored[:5],
            "content_profile_ref": content_profile_ref,
            "canva_hints": canva_hints,
        }

    if top1["score"] >= disamb_thresh:
        return {
            "status": "DISAMBIGUATE",
            "resolved_mode": "GUARD",
            "strategy": "canva_first",
            "selected_source": None,
            "selected_id": None,
            "selected_name": None,
            "archetype_id": None,
            "mapped_style_id": None,
            "match_score": top1["score"],
            "margin": margin,
            "reasons": [f"Top candidates are close or below auto threshold ({top1['score']:.2f}, margin {margin:.2f})."],
            "recommended_action": "disambiguate",
            "fallback_used": False,
            "candidates": scored[:3],
            "content_profile_ref": content_profile_ref,
            "canva_hints": canva_hints,
            "clarification_questions": [
                {
                    "id": "Q_CANVA_TEMPLATE",
                    "stage": "template_selection",
                    "field": "canva_template",
                    "blocking": True,
                    "question": "Tìm thấy nhiều Canva template/design gần tương đương — bạn muốn dùng mẫu nào?",
                    "options": [f"{c['name']} ({c['id']}, score={c['score']:.2f}, action={c['action']})" for c in scored[:3]],
                }
            ],
        }

    return {
        "status": "NO_MATCH",
        "resolved_mode": "GUARD",
        "strategy": "canva_first",
        "selected_source": None,
        "selected_id": None,
        "selected_name": None,
        "archetype_id": None,
        "mapped_style_id": None,
        "match_score": top1["score"],
        "margin": margin,
        "reasons": [
            f"No Canva candidate exceeded disambiguate threshold >= {disamb_thresh:.2f} (best={top1['score']:.2f}).",
            "Recommend Canva create-design with outline + top candidates as references if available.",
        ],
        "recommended_action": "create-design",
        "fallback_used": False,
        "candidates": scored[:3],
        "content_profile_ref": content_profile_ref,
        "canva_hints": canva_hints,
    }


def _read_json_file(path: str | Path | None) -> Any:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _write_json(path: str | Path | None, data: Any) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Content-driven template profiler & matcher for slide-slop (Canva + Local).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_prof = sub.add_parser("profile", help="Build .anti-slop/content_profile.json from brief/source/slide_spec.")
    p_prof.add_argument("--brief", default="")
    p_prof.add_argument("--source-file", default="")
    p_prof.add_argument("--slide-spec", default="")
    p_prof.add_argument("--lang", default="")
    p_prof.add_argument("--audience", default="")
    p_prof.add_argument("--purpose", default="")
    p_prof.add_argument("--style-hint", default="")
    p_prof.add_argument("--brand-kit-id", default="")
    p_prof.add_argument("--template-source", default="auto", choices=["auto", "canva", "local"])
    p_prof.add_argument("--out", default=".anti-slop/content_profile.json")

    p_local = sub.add_parser("match-local", help="Match content profile against local archetypes.")
    p_local.add_argument("--profile", required=True)
    p_local.add_argument("--allow-generic-fallback", action="store_true")
    p_local.add_argument("--out", default=".anti-slop/template_selection.json")

    p_canva = sub.add_parser("rank-canva", help="Rank Canva Brand Templates / Designs JSON against a content profile.")
    p_canva.add_argument("--profile", required=True)
    p_canva.add_argument("--brand-templates-json", default="")
    p_canva.add_argument("--designs-json", default="")
    p_canva.add_argument("--brand-kits-json", default="")
    p_canva.add_argument("--out", default=".anti-slop/template_selection.json")

    args = parser.parse_args()

    if args.command == "profile":
        source_text = ""
        if args.source_file:
            source_text = Path(args.source_file).read_text(encoding="utf-8", errors="ignore")
        slide_spec = _read_json_file(args.slide_spec)
        prof = profile_content(
            brief=args.brief,
            source_text=source_text,
            slide_spec=slide_spec,
            language=args.lang or None,
            audience=args.audience,
            purpose=args.purpose,
            style_hint=args.style_hint,
            brand_kit_id=args.brand_kit_id or None,
            template_source=args.template_source,
        )
        _write_json(args.out, prof)
        print(json.dumps(prof, ensure_ascii=False, indent=2))
        return

    profile = _read_json_file(args.profile)
    if not isinstance(profile, dict):
        raise SystemExit(f"Profile not found or invalid JSON: {args.profile}")

    if args.command == "match-local":
        sel = match_local(profile, allow_generic_fallback=args.allow_generic_fallback)
        sel["content_profile_ref"] = str(args.profile)
        _write_json(args.out, sel)
        print(json.dumps(sel, ensure_ascii=False, indent=2))
        return

    if args.command == "rank-canva":
        sel = rank_canva_candidates(
            profile,
            brand_templates=_read_json_file(args.brand_templates_json),
            designs=_read_json_file(args.designs_json),
            brand_kits=_read_json_file(args.brand_kits_json),
            content_profile_ref=str(args.profile),
        )
        _write_json(args.out, sel)
        print(json.dumps(sel, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
