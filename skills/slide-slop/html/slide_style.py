"""Project the existing slide style YAML onto both offline HTML renderers."""
from __future__ import annotations

import re
from math import isfinite
from typing import Any

CANVAS_HEIGHT_IN = 7.5
_FONT_NAME = re.compile(r'[\w -]{1,80}\Z')
COVER_LAYOUTS = {'cover', 'corp_cover', 'ndr_cover'}


def _number(data: dict[str, Any], key: str, default: float) -> float:
    value = data.get(key)
    if value is None:
        return default
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError(f'Invalid slide style dimension: {key}')
    return value


def presentation_tokens(style: dict[str, Any], font_override: str | None = None) -> dict[str, str]:
    layout = style.get('layout_defaults') or {}
    margins = layout.get('margins') or {}
    fallback = style.get('font_fallback') or []
    fonts = dict.fromkeys(name for name in [font_override, style.get('font_family'), *fallback, 'Arial']
                          if isinstance(name, str) and _FONT_NAME.fullmatch(name))
    body_min = _number(style, 'min_font_pt', 14)
    # Some roles (e.g. table, citation) deliberately have separate sizes below the body minimum.
    body = max(body_min, _number(layout, 'body_pt', 16))
    academic = style.get('style_id') == 'academic-defense'  # documented role sizes not in YAML
    numbers = {
        'title': _number(layout, 'title_pt', 24), 'body': body,
        'lead': max(body_min, _number(layout, 'lead_pt', body)),
        'kicker': _number(layout, 'lead_pt', 14),
        'footer': _number(layout, 'footer_pt', 12),
        'table_header': _number(layout, 'table_header_pt', 18 if academic else body),
        'table_body': _number(layout, 'table_body_pt', 18 if academic else body),
    }
    variables = [f'--slide-{key.replace("_", "-")}-pt:{value:g}' for key, value in numbers.items()]
    variables.extend((f'--slide-x-in:{_number(margins, "x_in", .65):g}',
                      f'--slide-top-in:{_number(margins, "top_in", .35):g}',
                      f'--slide-footer-in:{_number(margins, "footer_in", .40):g}'))
    return {'variables': ';'.join(variables), 'font': ', '.join(f'"{name}"' for name in fonts),
            'align': 'center' if style.get('title_kind') == 'hero_phrase' else 'flex-start'}


def chrome(style: dict[str, Any], layout: str, *, corporate: bool = False) -> dict[str, bool]:
    defaults = style.get('layout_defaults') or {}
    forbidden = set(style.get('forbidden') or ())
    cover = layout in COVER_LAYOUTS
    # An explicit corporate brand/layout can retain the corporate footer; the plain keynote cannot.
    footer = corporate or defaults.get('show_footer', True)
    return {
        'section': bool(defaults.get('show_header_section', True)),
        'footer': bool(footer),
        'citation': bool(footer and not (cover and defaults.get('hide_citation_on_cover'))),
        'page_number': bool(footer and defaults.get('show_page_number', True)
                            and not (cover and defaults.get('hide_page_number_on_cover'))),
        'left_strip': 'border_left_strip' not in forbidden,
        'top_strip': not (forbidden & {'border_top_strip', 'top_edge_color_bar'}),
    }


def canvas_variables(width_in: float, height_in: float = CANVAS_HEIGHT_IN) -> str:
    """Length units derive from the actual board width, not the browser viewport."""
    return (f'--slide-aspect:{width_in / height_in:.9g};'
            f'--slide-inch:{100 / width_in:.9g}cqw;'
            f'--slide-point:{100 / (72 * width_in):.9g}cqw;'
            f'--slide-height:{100 * height_in / width_in:.9g}cqw')
