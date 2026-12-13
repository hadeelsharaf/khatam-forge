"""Spec to SVG, standard library only.

Usage: python -m patterns.render_svg [folder]
Renders every *.json spec in the folder (default: examples) to an .svg beside it.
"""

import json
import sys
from pathlib import Path

from .geometry import Polygon, centre, gaps, petals, placements, weave
from .spec import PatternSpec


def _polygon(points: Polygon, fill: str | None = None) -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{coords}"/>' if fill is None else f'<polygon fill="{fill}" points="{coords}"/>'


def render_svg(spec: PatternSpec) -> str:
    """Palette order: background, line, petals, centre stars, then extra petal colours.

    Each centre star holds a smaller core star in the last petal colour.
    Stars take the petal colours in turn by colour group, so with five or six
    colours neighbouring stars differ, and the small shapes in the gaps take the
    last one. With three colours the centre is the background.
    """
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *fills = (spec.shaded() if spec.one_colour else spec).palette
    centre_fill = fills[1] if len(fills) > 1 else background
    petal_fills = (fills[:1] + fills[2:]) or [background]
    places = placements(spec)
    outlines = "\n    ".join(_polygon(petals(spec, x, y, r)) for x, y, r, _ in places)
    coloured = "\n    ".join(
        _polygon(petals(spec, x, y, r), petal_fills[group % len(petal_fills)]) for x, y, r, group in places
    )
    centres = "\n    ".join(_polygon(centre(spec, x, y, r)) for x, y, r, _ in places)
    cores = "\n    ".join(_polygon(centre(spec, x, y, r, 2)) for x, y, r, _ in places)
    fillers = gaps(spec)
    outlines += "".join("\n    " + _polygon(shape) for shape in fillers)
    coloured += "".join("\n    " + _polygon(shape, petal_fills[-1]) for shape in fillers)
    width = spec.line.width
    strap = width * (5 if spec.line.interlace else 1)
    inner = width * 3

    layers = [
        f'<g stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {coloured}\n  </g>',
        f'<g fill="{centre_fill}" stroke="{line}" stroke-width="{strap}" '
        f'stroke-linejoin="round">\n    {centres}\n  </g>',
        f'<g fill="{petal_fills[-1]}" stroke="{line}" stroke-width="{strap}" '
        f'stroke-linejoin="round">\n    {cores}\n  </g>',
    ]
    if spec.line.interlace:
        # Wide straps: a background-coloured band with a thin edge on each side.
        # At every crossing one strap is drawn again on top, so it passes over the other.
        shapes = [petals(spec, x, y, r) for x, y, r, _ in places] + fillers
        shapes += [centre(spec, x, y, r, level) for x, y, r, _ in places for level in (1, 2)]
        bridges = "\n    ".join(
            '<polyline points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in piece) + '"/>'
            for piece in weave(shapes, 1.5 * strap)
        )
        layers += [
            f'<g fill="none" stroke="{background}" stroke-width="{inner}" '
            f'stroke-linejoin="round">\n    {outlines}\n    {centres}\n    {cores}\n  </g>',
            f'<g fill="none" stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {bridges}\n  </g>',
            f'<g fill="none" stroke="{background}" stroke-width="{inner}" stroke-linejoin="round" '
            f'stroke-linecap="round">\n    {bridges}\n  </g>',
        ]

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
