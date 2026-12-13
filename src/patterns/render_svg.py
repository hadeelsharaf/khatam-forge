"""Spec to SVG, standard library only.

Usage: python -m patterns.render_svg [folder]
Renders every *.json spec in the folder (default: examples) to an .svg beside it.
"""

import json
import sys
from pathlib import Path

from .geometry import Polygon, centre, gaps, petals, placements
from .spec import PatternSpec


def _polygon(points: Polygon, fill: str | None = None) -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{coords}"/>' if fill is None else f'<polygon fill="{fill}" points="{coords}"/>'


def render_svg(spec: PatternSpec) -> str:
    """Palette order: background, line, petals, centre stars, then extra petal colours.

    Stars take the petal colours in turn by colour group, so with five or six
    colours neighbouring stars differ, and the small shapes in the gaps take the
    last one. With three colours the centre is the background.
    """
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *fills = spec.palette
    centre_fill = fills[1] if len(fills) > 1 else background
    petal_fills = (fills[:1] + fills[2:]) or [background]
    places = placements(spec)
    outlines = "\n    ".join(_polygon(petals(spec, x, y, r)) for x, y, r, _ in places)
    coloured = "\n    ".join(
        _polygon(petals(spec, x, y, r), petal_fills[group % len(petal_fills)]) for x, y, r, group in places
    )
    centres = "\n    ".join(_polygon(centre(spec, x, y, r)) for x, y, r, _ in places)
    fillers = gaps(spec)
    outlines += "".join("\n    " + _polygon(shape) for shape in fillers)
    coloured += "".join("\n    " + _polygon(shape, petal_fills[-1]) for shape in fillers)
    width = spec.line.width

    layers = [
        f'<g stroke="{line}" stroke-width="{width * (3 if spec.line.interlace else 1)}" '
        f'stroke-linejoin="round">\n    {coloured}\n  </g>'
    ]
    if spec.line.interlace:
        # A thin background-coloured line inside the thick one reads as a woven strap.
        layers.append(
            f'<g fill="none" stroke="{background}" stroke-width="{width}" '
            f'stroke-linejoin="round">\n    {outlines}\n  </g>'
        )
    layers.append(
        f'<g fill="{centre_fill}" stroke="{line}" stroke-width="{width}" '
        f'stroke-linejoin="round">\n    {centres}\n  </g>'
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
