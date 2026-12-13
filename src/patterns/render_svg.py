"""Spec to SVG, standard library only.

Usage: python -m patterns.render_svg [folder]
Renders every *.json spec in the folder (default: examples) to an .svg beside it.
"""

import json
import sys
from pathlib import Path

from .geometry import Polygon, build, centres
from .spec import PatternSpec


def _polygon(points: Polygon) -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{coords}"/>'


def render_svg(spec: PatternSpec) -> str:
    """Palette order: background, line, then petal fill (falls back to background)."""
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *rest = spec.palette
    fill = rest[0] if rest else background
    shapes = "\n    ".join(_polygon(p) for p in build(spec))
    hearts = "\n    ".join(_polygon(p) for p in centres(spec))
    width = spec.line.width

    layers = [
        f'<g fill="{fill}" stroke="{line}" stroke-width="{width * (3 if spec.line.interlace else 1)}" '
        f'stroke-linejoin="round">\n    {shapes}\n  </g>'
    ]
    if spec.line.interlace:
        # A thin background-coloured line inside the thick one reads as a woven strap.
        layers.append(
            f'<g fill="none" stroke="{background}" stroke-width="{width}" '
            f'stroke-linejoin="round">\n    {shapes}\n  </g>'
        )
    # The centre star of each rosette, in the background colour with a plain line.
    layers.append(
        f'<g fill="{background}" stroke="{line}" stroke-width="{width}" '
        f'stroke-linejoin="round">\n    {hearts}\n  </g>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">\n'
        f'  <rect width="{w}" height="{h}" fill="{background}"/>\n  '
        + "\n  ".join(layers)
        + "\n</svg>\n"
    )


def render_folder(folder: Path) -> list[Path]:
    """Render each spec in `folder` and return the SVG paths written."""
    written = []
    for spec_path in sorted(folder.glob("*.json")):
        spec = PatternSpec.model_validate(json.loads(spec_path.read_text()))
        svg_path = spec_path.with_suffix(".svg")
        svg_path.write_text(render_svg(spec))
        written.append(svg_path)
    return written


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "examples")
    for path in render_folder(folder):
        print(f"wrote {path}")
