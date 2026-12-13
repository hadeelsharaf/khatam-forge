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


METAL_FILLS = ["#ffffff1f", "#ffffff38", "#ffffff0d", "#00000059"]  # greys over the dark background


def _metal_defs(w: int, h: int) -> str:
    """Brushed silver for the lines, a dark backdrop, and a soft glow for the lights."""
    stops = [(0, "#5d6168"), (0.3, "#e9ecf0"), (0.45, "#ffffff"), (0.6, "#aeb3bb"), (1, "#3f4349")]
    silver = "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops)
    return (
        f'<defs>\n    <linearGradient id="metal" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
        f'x2="{min(w, h) * 0.3:.0f}" y2="{min(w, h) * 0.3:.0f}" spreadMethod="reflect">{silver}</linearGradient>\n'
        f'    <radialGradient id="dark" cx="50%" cy="40%" r="75%">'
        f'<stop offset="0" stop-color="#3a3d43"/><stop offset="1" stop-color="#0c0d0f"/></radialGradient>\n'
        # A gradient per dot, not a blur filter: blurring a 4K canvas takes minutes.
        f'    <radialGradient id="glow"><stop offset="0.25" stop-color="#ffffff"/>'
        f'<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>\n  </defs>\n  '
    )


def render_svg(spec: PatternSpec) -> str:
    """Palette order: background, line, petals, centre stars, then extra petal colours.

    Each centre star holds a smaller core star in the last petal colour.
    Stars take the petal colours in turn by colour group, so with five or six
    colours neighbouring stars differ, and the small shapes in the gaps take the
    last one. With three colours the centre is the background.

    `metallic` ignores the palette: silver lines with moving highlights on a
    dark backdrop, grey fills, and a small glowing light in every star.
    """
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *fills = (spec.shaded() if spec.one_colour else spec).palette
    band = background  # the middle of a woven strap
    if spec.metallic:
        background, band, fills = "url(#dark)", "url(#metal)", METAL_FILLS
        line = "#08090a" if spec.line.interlace else band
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
            f'<g fill="none" stroke="{band}" stroke-width="{inner}" '
            f'stroke-linejoin="round">\n    {outlines}\n    {centres}\n    {cores}\n  </g>',
            f'<g fill="none" stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {bridges}\n  </g>',
            f'<g fill="none" stroke="{band}" stroke-width="{inner}" stroke-linejoin="round" '
            f'stroke-linecap="round">\n    {bridges}\n  </g>',
        ]

    if spec.metallic:
        lights = "".join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r / 6:.2f}"/>' for x, y, r, _ in places)
        layers.append(f'<g fill="url(#glow)">{lights}</g>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">\n'
        f"  {_metal_defs(w, h) if spec.metallic else ''}"
        f'<rect width="{w}" height="{h}" fill="{background}"/>\n  '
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
