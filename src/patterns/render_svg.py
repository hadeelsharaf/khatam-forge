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


def _mix(colour: str, other: int, share: float) -> str:
    """`colour` moved towards white (other=255) or black (other=0) by `share`."""
    hexes = colour.lstrip("#")[:6]
    hexes = hexes if len(hexes) == 6 else "".join(2 * digit for digit in hexes[:3])
    return "#" + "".join(f"{round(int(hexes[i : i + 2], 16) * (1 - share) + other * share):02x}" for i in (0, 2, 4))


def _metal_defs(w: int, h: int, base: str) -> str:
    """Polished metal in the colour `base` for the lines, a pale backdrop, and a soft glow for the lights."""
    stops = [(0, _mix(base, 0, 0.35)), (0.3, _mix(base, 255, 0.6)), (0.45, _mix(base, 255, 0.95)),
             (0.6, _mix(base, 255, 0.15)), (1, _mix(base, 0, 0.5))]
    metal = "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops)
    return (
        f'<defs>\n    <linearGradient id="metal" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
        f'x2="{min(w, h) * 0.3:.0f}" y2="{min(w, h) * 0.3:.0f}" spreadMethod="reflect">{metal}</linearGradient>\n'
        f'    <radialGradient id="backdrop" cx="50%" cy="40%" r="75%">'
        f'<stop offset="0" stop-color="{_mix(base, 255, 0.88)}"/>'
        f'<stop offset="1" stop-color="{_mix(base, 255, 0.62)}"/></radialGradient>\n'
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

    `metallic` draws everything in the third palette colour: polished metal
    lines with moving highlights on a pale backdrop, see-through fills, and
    a small glowing light in every star.
    """
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *fills = (spec.shaded() if spec.one_colour else spec).palette
    band = background  # the middle of a woven strap
    if spec.metallic:
        base = _mix(spec.palette[min(2, len(spec.palette) - 1)], 0, 0)
        background, band = "url(#backdrop)", "url(#metal)"
        fills = [base + alpha for alpha in ("66", "99", "33", "cc")]
        line = _mix(base, 0, 0.6) if spec.line.interlace else band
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
        f"  {_metal_defs(w, h, base) if spec.metallic else ''}"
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
