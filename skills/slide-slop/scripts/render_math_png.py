"""Render one LaTeX formula to OMML and to a transparent 300 DPI PNG (Owner: M2 · S1-08).

OMML comes first: it is PowerPoint's own equation format, so the formula on the slide can be edited by
hand (see render_math_omml.py). The PNG, drawn by matplotlib mathtext without a TeX install, is the fallback
for apps that cannot read OMML and for the few formulas that cannot be converted.

mathtext draws some unsupported input wrongly without raising (missing glyphs, `\\not`, `&`,
a trailing backslash...). This script rejects those cases: it either writes a complete image
or reports why there is none, and leaves the image path untouched.

Usage:
    python skills/slide-slop/scripts/render_math_png.py --latex '\\frac{a}{b}' --out .anti-slop/math/f1.png
    python skills/slide-slop/scripts/render_math_png.py --latex='-x^2' --out .anti-slop/math/f2.png

Writes f1.omml.xml and f1.png, then prints JSON:
    editable      true  -> put the formula in `math_latex`; the slide gets an editable equation
    output_path   path of the PNG for `math_png_path`, or null (then see `png_error`)
    omml_error    why the formula stays a picture, when `editable` is false
Exit code: 0 = SAVED, 1 = ERROR (neither format worked, see `error_code`), 2 = wrong CLI arguments.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_math_omml import DEFAULT_COLOR, DEFAULT_FONT_SIZE_PT, MathRenderError, clean_latex, latex_to_omml  # noqa: E402

DPI = 300
MIN_FONT_SIZE_PT, MAX_FONT_SIZE_PT = 8.0, 200.0
MATH_FONT = "dejavuserif"  # the cm/stix fontsets lack Vietnamese glyphs; cm also drops bold Greek
PADDING_PX = 10
MAX_SIDE_PX = 20000

# Characters each alphabet really has; mathtext silently draws anything else as plain text.
_ALPHABETS = {
    "mathcal": (r"A-Z", "A-Z"),
    "mathscr": (r"A-Za-z", "A-Z, a-z"),
    "mathfrak": (r"A-Za-z", "A-Z, a-z"),
    "mathbb": (r"A-Za-z0-9", "A-Z, a-z, 0-9"),
}

# Rewrites that keep the mathematical meaning. Suggested only, never applied automatically.
_HINTS = (
    (r"\\(begin|end)(?![A-Za-z])|\\\\", "multi-line formulas and matrices are not supported: render one image per line, "
                                       "or crop the formula from the source document"),
    (r"\\(bm|textbf)(?![A-Za-z])", r"use \mathbf{...} or \boldsymbol{...}"),
    (r"\\(mathbf|mathrm|mathit|mathcal|mathbb|frac|dfrac|sqrt|text)(?![A-Za-z])(?!\s*[\[{])",
     r"write the braces, e.g. \frac{1}{2}, \sqrt{x}, \mathbf{x}"),
    (r"\\(tfrac|cfrac)(?![A-Za-z])", r"use \frac{...}{...} or \dfrac{...}{...}"),
    (r"\\[lr]Vert(?![A-Za-z])", r"use \Vert"),
    (r"\\[lr]vert(?![A-Za-z])", "use |"),
    (r"\\([bB]igg?)[lrm]?(?![A-Za-z])", r"use \left ... \right"),
    (r"\\(no)?limits(?![A-Za-z])|\\displaystyle(?![A-Za-z])", r"remove \limits, \nolimits and \displaystyle"),
    (r"\\operatorname\*", r"use \operatorname without *"),
    (r"\\(mbox|textrm|textit)(?![A-Za-z])", r"use \text{...}"),
    (r"\\stackrel(?![A-Za-z])", r"use \overset{...}{...}"),
    (r"\\le(?![A-Za-z])", r"use \leq"),
    (r"\\ge(?![A-Za-z])", r"use \geq"),
    (r"\\land(?![A-Za-z])", r"use \wedge"),
    (r"\\lor(?![A-Za-z])", r"use \vee"),
    (r"\\gets(?![A-Za-z])", r"use \leftarrow"),
    (r"\\implies(?![A-Za-z])", r"use \Rightarrow"),
    (r"\\iff(?![A-Za-z])", r"use \Leftrightarrow"),
)


class _GlyphWarnings(logging.Handler):
    """Collect mathtext warnings: it logs a missing glyph and draws a placeholder instead of raising."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def _require_matplotlib():
    try:
        import matplotlib
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
        from matplotlib.font_manager import FontProperties
        from matplotlib.mathtext import MathTextParser
        from matplotlib.patches import PathPatch
        from matplotlib.textpath import TextPath
        from matplotlib.transforms import Affine2D
        return matplotlib, FigureCanvasAgg, Figure, FontProperties, MathTextParser, PathPatch, TextPath, Affine2D
    except ImportError as exc:
        raise MathRenderError("MISSING_DEPENDENCY", f"matplotlib is required: pip install matplotlib ({exc})") from exc


def normalize_latex(latex: str) -> str:
    """Return the formula without outer math delimiters, or raise if mathtext would misread it."""
    text = clean_latex(latex)
    unescaped = re.sub(r"\\[\\$&]", "", text)
    math_only = re.sub(r"\\text\s*\{[^{}]*\}", "", unescaped)
    if "&" in math_only:
        raise MathRenderError("UNSUPPORTED_LATEX", "Alignment and matrices ('&') are not supported: "
                              "render one image per line, or crop the formula from the source document.")
    if re.search(r"\\not(?![A-Za-z])", math_only):
        raise MathRenderError("UNSUPPORTED_LATEX", r"\not is drawn detached from its symbol: use \neq, \notin...")
    for name, (allowed, label) in _ALPHABETS.items():
        for match in re.finditer(rf"\\{name}\s*\{{([^{{}}]*)\}}", math_only):
            if re.search(rf"[^{allowed}\s]", match.group(1)):
                raise MathRenderError(
                    "UNSUPPORTED_LATEX",
                    f"{match.group()} would lose its style: \\{name} only has {label}. Keep other symbols outside the braces.",
                )
    return text


def _parse_error(formula: str, exc: Exception) -> MathRenderError:
    reason = (str(exc).strip() or type(exc).__name__).splitlines()[-1]
    hints = [hint for pattern, hint in _HINTS if re.search(pattern, formula)]
    if "end of text, found '$'" in reason:  # mathtext gives no position for these
        reason = ("it stopped at a character it cannot read; look for an unmatched '}', a double quote, "
                  r"'%' or '#' without a backslash, or \& outside \text{...}")
    code = "UNSUPPORTED_LATEX" if hints or "Unknown symbol" in reason else "INVALID_LATEX"
    message = f"mathtext cannot parse the formula: {reason}"
    return MathRenderError(code, message + (f" | Hint: {'; '.join(hints)}." if hints else ""))


def _check_png(png: bytes) -> tuple[int, int]:
    """Re-open the encoded image so that an empty or clipped formula can never be reported as SAVED."""
    from PIL import Image  # hard dependency of matplotlib

    with Image.open(io.BytesIO(png)) as image:
        image.load()
        if image.mode != "RGBA":
            raise MathRenderError("RENDER_FAILED", f"Expected a transparent RGBA image, got {image.mode}.")
        ink = image.getchannel("A").getbbox()
        width, height = image.size
    if ink is None:
        raise MathRenderError("EMPTY_FORMULA", "The formula has no visible symbol.")
    if ink[0] == 0 or ink[1] == 0 or ink[2] == width or ink[3] == height:
        raise MathRenderError("RENDER_FAILED", "The formula touches the image border and may be clipped.")
    return width, height


def _draw(formula: str, font_size_pt: float, color: str) -> bytes:
    (matplotlib, FigureCanvasAgg, Figure, FontProperties, MathTextParser,
     PathPatch, TextPath, Affine2D) = _require_matplotlib()

    source = f"${formula}$"
    warnings = _GlyphWarnings()
    logger = logging.getLogger("matplotlib.mathtext")
    previous = logger.level, logger.propagate, logger.disabled

    with matplotlib.rc_context():
        matplotlib.rcdefaults()  # a user's matplotlibrc must not change the output
        prop = FontProperties(size=font_size_pt, math_fontfamily=MATH_FONT)
        logger.addHandler(warnings)
        logger.setLevel(logging.WARNING)
        logger.propagate = logger.disabled = False
        try:
            # A new parser each time: a cached result would not repeat its missing-glyph warnings.
            parsed = MathTextParser("path").parse(source, dpi=72, prop=prop)
            if warnings.messages:
                raise MathRenderError("UNSUPPORTED_CHARACTER", " ".join(dict.fromkeys(warnings.messages)))
            if not parsed.glyphs and not parsed.rects:
                raise MathRenderError("EMPTY_FORMULA", "The formula has no visible symbol.")
            path = TextPath((0, 0), source, size=font_size_pt, prop=prop)
        except MathRenderError:
            raise
        except (ValueError, RecursionError) as exc:
            raise _parse_error(formula, exc) from exc
        finally:
            logger.removeHandler(warnings)
            logger.setLevel(previous[0])
            logger.propagate, logger.disabled = previous[1:]

        # Size the canvas from the real outline, not from font metrics, so nothing is cut off.
        box = path.get_extents()
        scale = DPI / 72.0
        width = math.ceil(box.width * scale) + 2 * PADDING_PX
        height = math.ceil(box.height * scale) + 2 * PADDING_PX
        if max(width, height) > MAX_SIDE_PX:
            raise MathRenderError(
                "FORMULA_TOO_LARGE",
                f"The image would be {width}x{height}px (limit {MAX_SIDE_PX}px): split the formula or reduce the font size.",
            )
        figure = Figure(figsize=((width + 0.01) / DPI, (height + 0.01) / DPI), dpi=DPI)
        FigureCanvasAgg(figure)
        to_pixels = Affine2D().translate(-box.x0, -box.y0).scale(scale).translate(PADDING_PX, PADDING_PX)
        figure.add_artist(PathPatch(path, facecolor=color, linewidth=0, transform=to_pixels))
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=DPI, transparent=True)
        return buffer.getvalue()


def _write_atomic(target: Path, data: bytes) -> None:
    """Write next to the target, then swap, so a failure never leaves a partial PNG."""
    temp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp.write_bytes(data)
        os.replace(temp, target)
    except OSError as exc:
        if temp.is_file():
            temp.unlink()
        raise MathRenderError("OUTPUT_ERROR", f"Cannot write '{target}': {exc}") from exc


def render_math_png(
    latex: str,
    out_path: str | Path,
    font_size_pt: float = DEFAULT_FONT_SIZE_PT,
    color: str = DEFAULT_COLOR,
) -> dict[str, Any]:
    """Render `latex` to `out_path`. Raise MathRenderError, writing nothing, if it cannot be drawn faithfully.

    `width_in` / `height_in` in the result are the size at which the text is exactly `font_size_pt`.
    """
    target = Path(out_path)
    if target.suffix.lower() != ".png":
        raise MathRenderError("INVALID_ARGUMENT", f"The output file must end with .png, got '{out_path}'.")
    if not MIN_FONT_SIZE_PT <= font_size_pt <= MAX_FONT_SIZE_PT:
        raise MathRenderError("INVALID_ARGUMENT", f"Font size must be {MIN_FONT_SIZE_PT:g}-{MAX_FONT_SIZE_PT:g}pt, got {font_size_pt}.")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise MathRenderError("INVALID_ARGUMENT", f"Color must look like #14181F, got '{color}'.")

    png = _draw(normalize_latex(latex), font_size_pt, color)
    width, height = _check_png(png)
    _write_atomic(target, png)
    return {
        "status": "SAVED",
        "output_path": str(target),
        "dpi": DPI,
        "font_size_pt": font_size_pt,
        "width_px": width,
        "height_px": height,
        "width_in": round(width / DPI, 3),
        "height_in": round(height / DPI, 3),
    }


def render_math(
    latex: str,
    out_path: str | Path,
    font_size_pt: float = DEFAULT_FONT_SIZE_PT,
    color: str = DEFAULT_COLOR,
) -> dict[str, Any]:
    """Write the editable OMML and the fallback PNG next to each other. Raise only if neither can be made."""
    result: dict[str, Any] = {"status": "SAVED", "editable": False, "omml_path": None, "output_path": None}
    png_error = None
    try:
        result.update(render_math_png(latex, out_path, font_size_pt, color))
    except MathRenderError as exc:
        if exc.code in ("INVALID_ARGUMENT", "OUTPUT_ERROR", "EMPTY_FORMULA"):  # wrong for both formats
            raise
        png_error = exc
        result["png_error"] = {"error_code": exc.code, "message": str(exc)}
    try:
        omml = etree.tostring(latex_to_omml(latex, font_size_pt, color), encoding="utf-8", xml_declaration=True)
    except MathRenderError as exc:
        if png_error:
            raise png_error from exc
        result["omml_error"] = {"error_code": exc.code, "message": str(exc)}
        return result
    target = Path(out_path).with_suffix(".omml.xml")
    _write_atomic(target, omml)
    result.update(editable=True, omml_path=str(target))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Render one LaTeX formula to editable OMML and a transparent 300 DPI PNG")
    parser.add_argument("--latex", required=True, help="Formula, with or without $...$. Use --latex='-x' if it starts with '-'")
    parser.add_argument("--out", required=True, help="Output .png path; the OMML is written next to it as .omml.xml")
    parser.add_argument("--font-size", type=float, default=DEFAULT_FONT_SIZE_PT, help="Font size in pt (default: %(default)s)")
    parser.add_argument("--color", default=DEFAULT_COLOR, help="Formula color as #RRGGBB (default: %(default)s)")
    args = parser.parse_args()

    try:
        result = render_math(args.latex, args.out, font_size_pt=args.font_size, color=args.color)
    except MathRenderError as exc:
        # ASCII-only JSON: a Windows console code page cannot always print Vietnamese or math symbols.
        print(json.dumps({"status": "ERROR", "error_code": exc.code, "message": str(exc)}, indent=2))
        sys.exit(1)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
