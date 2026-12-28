"""Internal clean-room brand & logo engine for M4 slide layouts (western-keynote + enterprise).

Customized from market kit research (overset/layout geometry, slidegauge a11y/contrast,
Templafy/Frontify brand governance concepts) without external dependencies beyond
Pillow (optional) and PyYAML/python-pptx already used by the repo.
"""

from __future__ import annotations

import base64
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]

# Normalized logo positions compatible with pptx_adapter.py's draw_logo enum
VALID_LOGO_POSITIONS = {"top_right", "top_left", "bottom_right", "bottom_left", "hidden", "center"}

POSITION_ALIASES: dict[str, str] = {
    "top-left": "top_left",
    "top-left-corner": "top_left",
    "header-left": "top_left",
    "top_left": "top_left",
    "top-right": "top_right",
    "header-right": "top_right",
    "header": "top_right",
    "top_right": "top_right",
    "bottom-left": "bottom_left",
    "footer-left": "bottom_left",
    "bottom_left": "bottom_left",
    "bottom-right": "bottom_right",
    "footer-right": "bottom_right",
    "bottom_right": "bottom_right",
    "hero-center": "center",
    "hero_center": "center",
    "center": "center",
    "hidden": "hidden",
    "none": "hidden",
}

ENTERPRISE_DEFAULT_PALETTE: dict[str, str] = {
    "background": "#FFFFFF",
    "text": "#222222",
    "accent": "#1D6FA5",
    "accent_soft": "#EFF6FF",
    "alert": "#B91C1C",
    "muted": "#6B7280",
    "surface": "#F8FAFC",
    "border": "#E2E8F0",
    "bg_dark": "#111827",
    "text_on_dark": "#FFFFFF",
    "muted_on_dark": "#CBD5E1",
    "accent_on_dark": "#38BDF8",
    "surface_on_dark": "#1F2937",
    "border_on_dark": "#334155",
}

ENTERPRISE_THEME_PRESETS: dict[str, dict[str, str]] = {
    "nvidia-gtc-dark": {
        "background": "#000000",
        "text": "#FFFFFF",
        "accent": "#76B900",
        "accent_soft": "#1A1A1A",
        "alert": "#FF6B6B",
        "muted": "#B3B3B3",
        "surface": "#1A1A1A",
        "border": "#3C3C3C",
        "bg_dark": "#000000",
        "text_on_dark": "#FFFFFF",
        "muted_on_dark": "#B3B3B3",
        "accent_on_dark": "#76B900",
        "surface_on_dark": "#1A1A1A",
        "border_on_dark": "#3C3C3C",
    },
    "apple-bento-dark": {
        "background": "#000000",
        "text": "#F5F5F7",
        "accent": "#2997FF",
        "accent_soft": "#1D1D1F",
        "alert": "#FF6B6B",
        "muted": "#86868B",
        "surface": "#1D1D1F",
        "border": "#2C2C2E",
        "bg_dark": "#000000",
        "text_on_dark": "#F5F5F7",
        "muted_on_dark": "#86868B",
        "accent_on_dark": "#2997FF",
        "surface_on_dark": "#1D1D1F",
        "border_on_dark": "#2C2C2E",
    },
    "microsoft-fluent-light": {
        "background": "#FFFFFF",
        "text": "#1B1A19",
        "accent": "#0F6CBD",
        "accent_soft": "#EFF6FC",
        "alert": "#C50F1F",
        "muted": "#605E5C",
        "surface": "#F5F7FA",
        "border": "#E1E6EB",
        "bg_dark": "#111016",
        "text_on_dark": "#FFFFFF",
        "muted_on_dark": "#C8C6C4",
        "accent_on_dark": "#4CC2FF",
        "surface_on_dark": "#1F1E24",
        "border_on_dark": "#3A383F",
    },
    "ndr-dark-2026": {
        "background": "#000000",
        "text": "#FFFFFF",
        "accent": "#76B900",
        "accent_soft": "#111317",
        "alert": "#EF4444",
        "muted": "#A6A6A6",
        "surface": "#111317",
        "border": "#262A30",
        "bg_dark": "#000000",
        "text_on_dark": "#FFFFFF",
        "muted_on_dark": "#A6A6A6",
        "accent_on_dark": "#76B900",
        "surface_on_dark": "#111317",
        "border_on_dark": "#262A30",
    },
    "ndr-light-2026": {
        "background": "#FFFFFF",
        "text": "#111827",
        "accent": "#1A6EA6",
        "accent_soft": "#EFF6FC",
        "alert": "#C50F1F",
        "muted": "#5B6472",
        "surface": "#F5F8FC",
        "border": "#D8E2EC",
        "bg_dark": "#0F2744",
        "text_on_dark": "#FFFFFF",
        "muted_on_dark": "#CBD5E1",
        "accent_on_dark": "#52B8F5",
        "surface_on_dark": "#172E47",
        "border_on_dark": "#2C4663",
    },
}

# WCAG optimal luminance crossover for white vs black text/logo contrast
WCAG_LUMINANCE_CROSSOVER = 0.179


def normalize_position(pos: str | None, default: str = "top_right") -> str:
    if not pos:
        return default
    key = str(pos).strip().lower().replace(" ", "_")
    if key in VALID_LOGO_POSITIONS:
        return key
    return POSITION_ALIASES.get(str(pos).strip().lower(), default)


def _resolve_path(raw: str | None, base_dir: Path | None = None) -> str | None:
    if not raw:
        return None
    p = Path(raw)
    if p.is_absolute():
        return str(p) if p.exists() else None
    candidates = []
    if base_dir:
        candidates.append(base_dir / p)
    candidates.append(REPO_ROOT / p)
    candidates.append(Path.cwd() / p)
    for c in candidates:
        if c.exists():
            return str(c.resolve())
    return str(p)


def load_brand_kit(path_or_dict: str | dict[str, Any] | None) -> dict[str, Any]:
    """Load a brand_kit.yaml file or return an inline dict."""
    if not path_or_dict:
        return {}
    if isinstance(path_or_dict, dict):
        return dict(path_or_dict)
    raw_path = Path(str(path_or_dict))
    resolved = _resolve_path(str(path_or_dict))
    actual = Path(resolved) if resolved and Path(resolved).exists() else raw_path
    if not actual.exists():
        return {}
    data = yaml.safe_load(actual.read_text(encoding="utf-8")) or {}
    base_dir = actual.resolve().parent
    # Resolve logo paths relative to brand kit file or repo root
    for key in (
        "logo_path_dark_bg",
        "logo_path_light_bg",
        "logo_mono_path",
        "logo_icon_path",
        "logo_path",
    ):
        if data.get(key):
            data[key] = _resolve_path(data[key], base_dir)
    return data


# ---------------------------------------------------------------------------
# WCAG color math & Pillow color helpers
# ---------------------------------------------------------------------------

def hex_to_rgb_int(hex_color: str) -> tuple[int, int, int]:
    h = (hex_color or "#000000").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return (0, 0, 0)
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return (0, 0, 0)


def relative_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb_int(hex_color)

    def _lin(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return round(0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b), 6)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    l1 = relative_luminance(hex_a)
    l2 = relative_luminance(hex_b)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def darken_for_contrast(hex_color: str, bg_hex: str = "#FFFFFF", min_ratio: float = 4.5) -> str:
    """Darken an accent color stepwise until WCAG AA contrast is met on light backgrounds."""
    if contrast_ratio(hex_color, bg_hex) >= min_ratio:
        return hex_color
    r, g, b = hex_to_rgb_int(hex_color)
    best = hex_color
    for factor in (0.85, 0.75, 0.65, 0.55, 0.45, 0.35, 0.25):
        nr, ng, nb = int(r * factor), int(g * factor), int(b * factor)
        cand = f"#{nr:02X}{ng:02X}{nb:02X}"
        best = cand
        if contrast_ratio(cand, bg_hex) >= min_ratio:
            return cand
    return best


def extract_dominant_colors(image_path: str, top_n: int = 5) -> list[dict[str, Any]]:
    """Extract dominant visible RGB colors from a logo PNG using Pillow (clean-room)."""
    p = Path(image_path)
    if not p.exists():
        return []
    try:
        from PIL import Image
    except ImportError:
        return []
    img = Image.open(p).convert("RGBA")
    # Downsample for speed while preserving visible pixels
    img.thumbnail((160, 160))
    pixels = list(img.getdata())
    counts: dict[tuple[int, int, int], int] = {}
    for r, g, b, a in pixels:
        if a < 64:
            continue
        # Quantize lightly to group near colors
        q = (r // 16 * 16, g // 16 * 16, b // 16 * 16)
        counts[q] = counts.get(q, 0) + 1
    total = sum(counts.values())
    if not total:
        return []
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    out: list[dict[str, Any]] = []
    for (r, g, b), cnt in ranked:
        hex_val = f"#{r:02X}{g:02X}{b:02X}"
        out.append({
            "hex": hex_val,
            "pct": round(cnt * 100.0 / total, 1),
            "luminance": relative_luminance(hex_val),
        })
    return out


def image_intrinsic_aspect(image_path: str) -> float | None:
    p = Path(image_path)
    if not p.exists():
        return None
    try:
        from PIL import Image
        with Image.open(p) as im:
            w, h = im.size
            return round(w / h, 4) if h else None
    except Exception:
        return None


def logo_to_data_uri(path: str | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    ext = p.suffix.lower()
    mime = {
        ".png": "image/png",
        ".svg": "image/svg+xml",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(ext, "application/octet-stream")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


# ---------------------------------------------------------------------------
# Brand & variant resolution
# ---------------------------------------------------------------------------

def resolve_corporate_brand(spec: dict[str, Any], style: dict[str, Any] | None = None) -> dict[str, Any]:
    """Merge brand_kit.yaml + inline spec.brand + style defaults into a normalized context.

    Avoids conflict between brand_kit.template.yaml (top-left/header-right/hero-center)
    and pptx_adapter.py (top_left/top_right/...).
    """
    style = style or {}
    raw_brand = dict(spec.get("brand") or {})

    kit_path = raw_brand.get("brand_kit_path") or raw_brand.get("brand_kit")
    kit = load_brand_kit(kit_path) if kit_path else {}

    # Merge precedence: palette_override > brand_kit.palette > kit top-level colors > theme preset > enterprise defaults
    theme_name = (
        raw_brand.get("corporate_theme")
        or kit.get("theme_preset")
        or "enterprise-minimal-light"
    )
    palette = ENTERPRISE_DEFAULT_PALETTE.copy()
    if theme_name in ENTERPRISE_THEME_PRESETS:
        palette.update(ENTERPRISE_THEME_PRESETS[theme_name])
    palette.update(style.get("palette") or {})
    if kit:
        if kit.get("brand_primary"):
            palette["accent"] = kit["brand_primary"]
        if kit.get("brand_accent"):
            palette["accent_on_dark"] = kit["brand_accent"]
        if kit.get("neutral_dark"):
            palette["bg_dark"] = kit["neutral_dark"]
        if kit.get("neutral_light"):
            palette["background"] = kit["neutral_light"]
        palette.update(kit.get("palette") or {})
    else:
        if theme_name not in ENTERPRISE_THEME_PRESETS:
            # Corporate mode without external kit defaults to clean enterprise light palette
            palette = ENTERPRISE_DEFAULT_PALETTE.copy()
    palette.update(raw_brand.get("palette_override") or {})
    # Keep accent synced for single-accent dark themes
    if theme_name in {"nvidia-gtc-dark", "apple-bento-dark", "ndr-dark-2026"} and not raw_brand.get("palette_override"):
        palette["accent"] = palette["accent_on_dark"]

    # Surface mode resolution: light | dark | mixed | auto (template flag 'ask' -> auto at render time)
    raw_sm = str(raw_brand.get("surface_mode") or kit.get("surface_mode") or "auto").strip().lower()
    if raw_sm not in {"light", "dark", "mixed", "auto"}:
        raw_sm = "auto"
    surface_mode = raw_sm
    if surface_mode == "light":
        # Adapt a dark theme into a clean light-mode palette with WCAG-AA safe accent
        light_bg = kit.get("neutral_light") if kit and kit.get("neutral_light") and relative_luminance(str(kit.get("neutral_light"))) > 0.7 else "#FFFFFF"
        palette["background"] = light_bg
        palette["text"] = "#111827"
        palette["muted"] = "#5B6472"
        palette["surface"] = "#F3F5F8"
        palette["border"] = "#D9E0E8"
        palette["accent_soft"] = "#EFF6FC"
        palette["accent"] = darken_for_contrast(palette.get("accent", "#0F6CBD"), light_bg, 4.5)
        if palette.get("accent_secondary"):
            palette["accent_secondary"] = darken_for_contrast(palette["accent_secondary"], light_bg, 4.5)

    # Variants resolution
    variants: dict[str, str | None] = {}
    if kit:
        variants["dark_bg"] = _resolve_path(kit.get("logo_path_dark_bg"))
        variants["light_bg"] = _resolve_path(kit.get("logo_path_light_bg"))
        variants["mono"] = _resolve_path(kit.get("logo_mono_path"))
        variants["icon"] = _resolve_path(kit.get("logo_icon_path"))
    raw_variants = raw_brand.get("logo_variants") or {}
    if isinstance(raw_variants, dict):
        for k, v in raw_variants.items():
            resolved = _resolve_path(v)
            if resolved:
                variants[k] = resolved
    single_logo = _resolve_path(raw_brand.get("logo_path") or kit.get("logo_path"))
    if single_logo:
        variants.setdefault("default", single_logo)
    cover_bg_image = _resolve_path(raw_brand.get("cover_bg_image") or kit.get("cover_bg_image"))

    for k in list(variants.keys()):
        if variants[k] and not Path(str(variants[k])).exists():
            base_candidate = REPO_ROOT / str(variants[k])
            if base_candidate.exists():
                variants[k] = str(base_candidate.resolve())
            else:
                variants[k] = None

    # Position mapping per layout
    raw_pos_map = raw_brand.get("logo_position_by_layout") or kit.get("logo_position_by_layout") or {
        "cover": "top_left",
        "content": "top_left",
        "section_divider": "center",
        "closing_cta": "top_left",
    }
    pos_map = {k: normalize_position(v) for k, v in raw_pos_map.items()}

    # Boundaries
    safe_margin_in = float(
        raw_brand.get("safe_margin_in")
        or kit.get("safe_margin_in")
        or (style.get("layout_defaults") or {}).get("margins", {}).get("x_in", 0.65)
    )
    clearspace_in = float(raw_brand.get("logo_clearspace_in") or kit.get("logo_clearspace_in") or 0.30)
    min_logo_h = float(raw_brand.get("min_logo_height_in") or kit.get("min_logo_height_in") or 0.45)
    lum_threshold = float(
        raw_brand.get("luminance_threshold")
        or kit.get("luminance_threshold")
        or WCAG_LUMINANCE_CROSSOVER
    )
    alt_text = (
        raw_brand.get("logo_alt_text")
        or kit.get("logo_alt_text")
        or f"{raw_brand.get('company_name') or kit.get('company_name') or 'Company'} logo"
    )

    company_name = raw_brand.get("company_name") or kit.get("company_name") or ""
    tagline = raw_brand.get("tagline") or kit.get("tagline") or ""

    return {
        "company_name": company_name,
        "tagline": tagline,
        "font_family": raw_brand.get("font_override") or kit.get("font_family") or style.get("font_family") or "Arial",
        "palette": palette,
        "variants": {k: v for k, v in variants.items() if v},
        "logo_position_by_layout": pos_map,
        "default_position": normalize_position(
            raw_brand.get("logo_position") or pos_map.get("content") or "top_left"
        ),
        "safe_margin_in": safe_margin_in,
        "logo_clearspace_in": clearspace_in,
        "min_logo_height_in": min_logo_h,
        "luminance_threshold": lum_threshold,
        "alt_text": alt_text,
        "corporate_theme": theme_name,
        "surface_mode": surface_mode,
        "cover_bg_image": cover_bg_image if cover_bg_image and Path(cover_bg_image).exists() else None,
        "show_footer": bool(raw_brand.get("show_page_number", True)),
        "source_sample": kit.get("sample_reference") or raw_brand.get("source_sample") or "",
    }


def choose_logo_variant(brand_ctx: dict[str, Any], bg_hex: str) -> tuple[str | None, str]:
    """Select optimal logo PNG path based on background luminance.

    Returns: (logo_path, variant_key)
    """
    variants = brand_ctx.get("variants") or {}
    lum = relative_luminance(bg_hex)
    threshold = float(brand_ctx.get("luminance_threshold", WCAG_LUMINANCE_CROSSOVER))
    is_dark_bg = lum < threshold

    if is_dark_bg:
        order = ["dark_bg", "mono", "default", "light_bg"]
    else:
        order = ["light_bg", "default", "mono", "dark_bg"]

    for key in order:
        path = variants.get(key)
        if path and Path(path).exists():
            return path, key
    # Last resort: any existing variant
    for key, path in variants.items():
        if path and Path(path).exists():
            return path, key
    return None, "missing"


def place_logo(
    slide,
    prs,
    brand_ctx: dict[str, Any],
    bg_hex: str,
    layout_name: str = "content",
    position_override: str | None = None,
    height_in_override: float | None = None,
    width_in_override: float | None = None,
) -> dict[str, Any] | None:
    """Place logo with aspect-ratio lock, safe margin check, clearspace, and alt text."""
    from pptx.util import Inches

    pos_map = brand_ctx.get("logo_position_by_layout") or {}
    if position_override:
        pos = normalize_position(position_override)
    elif layout_name in pos_map:
        pos = pos_map[layout_name]
    elif layout_name.startswith("corp_cover") or layout_name == "cover":
        pos = pos_map.get("cover", "top_left")
    elif "closing" in layout_name or layout_name == "cta":
        pos = pos_map.get("closing_cta", "top_left")
    else:
        pos = pos_map.get("content", brand_ctx.get("default_position", "top_left"))

    if pos == "hidden":
        return None

    logo_path, variant_key = choose_logo_variant(brand_ctx, bg_hex)
    if not logo_path or not Path(logo_path).exists():
        return None

    intrinsic_ratio = image_intrinsic_aspect(logo_path) or 3.75
    margin_in = float(brand_ctx.get("safe_margin_in", 0.55))
    clearspace_in = float(brand_ctx.get("logo_clearspace_in", 0.30))

    # Target height / width preserving intrinsic ratio
    if height_in_override:
        h_in = float(height_in_override)
        w_in = round(h_in * intrinsic_ratio, 4)
    elif width_in_override:
        w_in = float(width_in_override)
        h_in = round(w_in / intrinsic_ratio, 4)
    else:
        h_in = max(float(brand_ctx.get("min_logo_height_in", 0.45)), 0.56 if layout_name.startswith("corp_") else 0.44)
        w_in = round(h_in * intrinsic_ratio, 4)

    w_slide_in = prs.slide_width / 914400.0
    h_slide_in = prs.slide_height / 914400.0

    # Position inside safe margins
    if pos == "top_left":
        left_in = margin_in
        top_in = margin_in
    elif pos == "top_right":
        left_in = w_slide_in - margin_in - w_in
        top_in = margin_in
    elif pos == "bottom_left":
        left_in = margin_in
        top_in = h_slide_in - margin_in - h_in
    elif pos == "bottom_right":
        left_in = w_slide_in - margin_in - w_in
        top_in = h_slide_in - margin_in - h_in
    else:  # center
        left_in = round((w_slide_in - w_in) / 2.0, 4)
        top_in = round((h_slide_in - h_in) / 2.0, 4)

    # Safety clamp inside slide bounds
    left_in = max(margin_in * 0.5, min(left_in, w_slide_in - margin_in - w_in))
    top_in = max(margin_in * 0.5, min(top_in, h_slide_in - margin_in - h_in))

    pic = slide.shapes.add_picture(
        logo_path,
        Inches(left_in),
        Inches(top_in),
        width=Inches(w_in),
        height=Inches(h_in),
    )
    pic.name = "BrandLogo"
    pic._element.nvPicPr.cNvPr.set("descr", str(brand_ctx.get("alt_text") or "Company logo"))

    rendered_ratio = round(float(pic.width) / float(pic.height), 4) if pic.height else intrinsic_ratio

    return {
        "shape_name": "BrandLogo",
        "variant_key": variant_key,
        "path": logo_path,
        "bg_hex": bg_hex,
        "bg_luminance": relative_luminance(bg_hex),
        "position": pos,
        "left_in": round(left_in, 3),
        "top_in": round(top_in, 3),
        "width_in": round(w_in, 3),
        "height_in": round(h_in, 3),
        "right_in": round(left_in + w_in, 3),
        "bottom_in": round(top_in + h_in, 3),
        "clearspace_in": clearspace_in,
        "safe_margin_in": margin_in,
        "rendered_ratio": rendered_ratio,
        "intrinsic_ratio": intrinsic_ratio,
        "aspect_preserved": abs(rendered_ratio - intrinsic_ratio) <= 0.02,
        "inside_safe_margin": (
            left_in >= margin_in - 0.02
            and top_in >= margin_in - 0.02
            and (left_in + w_in) <= (w_slide_in - margin_in + 0.02)
            and (top_in + h_in) <= (h_slide_in - margin_in + 0.02)
        ),
    }


def check_optional_libreoffice_render(pptx_path: str | Path) -> dict[str, Any]:
    """Optional overset-inspired real render check; honest UNVERIFIED when soffice absent."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return {
            "status": "UNVERIFIED",
            "tool": "libreoffice",
            "reason": "LibreOffice/soffice not found on PATH; skipped real-render bbox audit (offline EMU geometry checks used instead).",
        }
    try:
        proc = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(Path(pptx_path).parent), str(pptx_path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "status": "RENDERED" if proc.returncode == 0 else "FAILED",
            "tool": soffice,
            "returncode": proc.returncode,
        }
    except Exception as exc:
        return {"status": "UNVERIFIED", "tool": soffice, "reason": str(exc)}
