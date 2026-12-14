"""Spec to SVG, standard library only.

Usage: python -m patterns.render_svg [folder]
Renders every *.json spec in the folder (default: examples) to an .svg beside it.
"""

import json
import math
import random
import sys
from pathlib import Path

from .geometry import Polygon, centre, curved_petals, gaps, lanterns, petals, placements, weave
from .spec import PatternSpec


STONE = "#efe7d8"  # the pale carved stone of the lantern net


def _polygon(points: Polygon, fill: str | None = None) -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{coords}"/>' if fill is None else f'<polygon fill="{fill}" points="{coords}"/>'


def _flower(x: float, y: float, radius: float, tips: Polygon) -> str:
    """Curved petals as one path: an arc from the centre to each tip and an arc back."""
    arc = f"A{radius:.2f},{radius:.2f} 0 0 1 "
    return '<path d="' + "".join(
        f"M{x:.2f},{y:.2f}{arc}{tx:.2f},{ty:.2f}{arc}{x:.2f},{y:.2f}" for tx, ty in tips
    ) + '"/>'


def _mix(colour: str, other: int, share: float) -> str:
    """`colour` moved towards white (other=255) or black (other=0) by `share`."""
    hexes = colour.lstrip("#")[:6]
    hexes = hexes if len(hexes) == 6 else "".join(2 * digit for digit in hexes[:3])
    return "#" + "".join(f"{round(int(hexes[i : i + 2], 16) * (1 - share) + other * share):02x}" for i in (0, 2, 4))


def _metal_defs(w: int, h: int, base: str) -> str:
    """Polished metal in the colour `base` for the lines, and a pale backdrop."""
    stops = [(0, _mix(base, 0, 0.15)), (0.35, _mix(base, 255, 0.4)), (0.5, _mix(base, 255, 0.85)),
             (0.65, _mix(base, 255, 0.25)), (1, _mix(base, 0, 0.25))]
    metal = "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops)
    return (
        f'<linearGradient id="metal" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
        f'x2="{min(w, h) * 0.45:.0f}" y2="{min(w, h) * 0.45:.0f}" spreadMethod="reflect">{metal}</linearGradient>\n'
        # A soft band of light across the whole image, laid over the fills like a glaze.
        f'    <linearGradient id="glaze" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.35"/>'
        f'<stop offset="0.5" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#000" stop-opacity="0.12"/></linearGradient>\n'
        f'    <radialGradient id="backdrop" cx="50%" cy="40%" r="75%">'
        f'<stop offset="0" stop-color="{_mix(base, 255, 0.88)}"/>'
        f'<stop offset="1" stop-color="{_mix(base, 255, 0.62)}"/></radialGradient>\n'
    )


def _effect_defs(spec: PatternSpec, background: str) -> str:
    """Filters and gradients for the glazed, relief and fade effects."""
    k = min(spec.canvas.width, spec.canvas.height) / 1080  # keep the look the same at every size
    whole = 'x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"'
    defs = ""
    if spec.effect == "glazed":
        defs += (
            f'<filter id="gloss" {whole}><feTurbulence type="fractalNoise" baseFrequency="{0.02 / k:.4f}" '
            f'numOctaves="2" seed="3" result="waves"/>'
            f'<feSpecularLighting in="waves" surfaceScale="{5 * k:.1f}" specularConstant="0.7" specularExponent="22" '
            f'lighting-color="#ffffff" result="shine"><feDistantLight azimuth="225" elevation="55"/></feSpecularLighting>'
            f'<feComposite in="shine" in2="SourceAlpha" operator="in" result="cut"/>'
            f'<feComposite in="SourceGraphic" in2="cut" operator="arithmetic" k2="1" k3="0.32"/></filter>\n'
        )
    if spec.effect == "relief":
        defs += (
            f'<filter id="relief" {whole}><feGaussianBlur in="SourceAlpha" stdDeviation="{2.2 * k:.1f}" result="soft"/>'
            f'<feSpecularLighting in="soft" surfaceScale="{6 * k:.1f}" specularConstant="0.9" specularExponent="16" '
            f'lighting-color="#ffffff" result="light"><feDistantLight azimuth="225" elevation="50"/></feSpecularLighting>'
            f'<feComposite in="light" in2="SourceAlpha" operator="in" result="lit"/>'
            f'<feOffset in="soft" dx="{4 * k:.1f}" dy="{5 * k:.1f}" result="moved"/>'
            f'<feComponentTransfer in="moved" result="shadow"><feFuncA type="linear" slope="0.4"/></feComponentTransfer>'
            f'<feMerge><feMergeNode in="shadow"/><feMergeNode in="SourceGraphic"/><feMergeNode in="lit"/></feMerge></filter>\n'
        )
    if spec.lantern == "stone":  # the shadow that lifts the stone net off the surface
        defs += (
            f'<filter id="lift" {whole}><feGaussianBlur in="SourceAlpha" stdDeviation="{3 * k:.1f}"/>'
            f'<feOffset dx="{4 * k:.1f}" dy="{5 * k:.1f}"/>'
            f'<feComponentTransfer><feFuncA type="linear" slope="0.45"/></feComponentTransfer>'
            f'<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>\n'
        )
    if spec.fade:
        # The gradient runs from the full pattern to the plain background. The pattern is gone
        # after `fade_after` percent of the way. The cover grows along a slow, smooth curve with no
        # visible edge, over the last three quarters of the part that shows the pattern.
        keep, steps = spec.fade_after / 100, 40
        cover = [((t / steps) ** 2 * (3 - 2 * t / steps)) ** 1.4 for t in range(steps + 1)]
        if spec.fade == "centre":  # the plain part is the middle, so the gradient runs outwards from it
            start, end, cover, tag = 1 - keep, 1 - keep / 4, cover[::-1], 'radialGradient id="fade" r="65%"'
        else:
            x1, y1, x2, y2 = {"top": (0, 1, 0, 0), "bottom": (0, 0, 0, 1), "left": (1, 0, 0, 0), "right": (0, 0, 1, 0)}[spec.fade]
            start, end, tag = keep / 4, keep, f'linearGradient id="fade" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"'
        stops = "".join(
            f'<stop offset="{start + (end - start) * t / steps:.3f}" stop-color="{background}" stop-opacity="{opacity:.3f}"/>'
            for t, opacity in enumerate(cover)
        )
        defs += f"<{tag}>{stops}</{tag.split()[0]}>\n"
    return defs


def render_svg(spec: PatternSpec) -> str:
    """Palette order: background, line, petals, centre stars, then extra petal colours.

    Each centre star holds a smaller core star in the last petal colour.
    Stars take the petal colours in turn by colour group, so with five or six
    colours neighbouring stars differ, and the small shapes in the gaps take the
    last one. With three colours the centre is the background.

    `metallic` draws everything in the third palette colour: polished metal
    lines with moving highlights on a pale backdrop, with tinted fills.

    `arcs` adds curved petals: circular arcs from each star's centre to its tips, crossing the straight lines.
    `lantern` lays Moroccan lantern shapes over the pattern: "tiles" cuts it into tiles, each in its own
    tone, with a wide pale joint; "stone" draws the same net as raised straps of carved stone.
    `effect` adds a finish: "glazed" (hand-made tiles) or "relief" (carved lines).
    `lines_only` leaves every shape unfilled, so only the lines show on the background.
    `fade` lets the pattern fade into the background, to leave room for text.
    `frame` draws one unit: the pattern cut to a hexagon, octagon or circle, with a border.
    """
    w, h = spec.canvas.width, spec.canvas.height
    background, line, *fills = (spec.shaded() if spec.one_colour else spec).palette
    band = background  # the middle of a woven strap
    if spec.metallic:
        base = _mix(spec.palette[min(2, len(spec.palette) - 1)], 0, 0)
        background, band = "url(#backdrop)", "url(#metal)"
        fills = [_mix(base, 255, 0.5), _mix(base, 255, 0.2), _mix(base, 255, 0.7), _mix(base, 0, 0.1)]
        line = _mix(base, 0, 0.45) if spec.line.interlace else band
    if spec.lines_only:
        fills = [background]  # every shape takes the background colour, so only the lines show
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
    if spec.arcs:
        # The petals are a little lighter than what lies under them. Their outlines
        # join the cores, so they take the same line as the stars in every style.
        flowers = "".join("\n    " + _flower(x, y, *curved_petals(spec, x, y, r)) for x, y, r, _ in places)
        layers.append(f'<g fill="#ffffff" fill-opacity="0.2" stroke="{line}" stroke-width="{strap}">{flowers}\n  </g>')
        cores += f'\n    <g fill="none">{flowers}\n    </g>'
    if spec.metallic:
        layers.append(f'<rect width="{w}" height="{h}" fill="url(#glaze)"/>')
    lines = []  # everything drawn on top of the fills
    if spec.line.interlace:
        # Wide straps: a background-coloured band with a thin edge on each side.
        # At every crossing one strap is drawn again on top, so it passes over the other.
        shapes = [petals(spec, x, y, r) for x, y, r, _ in places] + fillers
        shapes += [centre(spec, x, y, r, level) for x, y, r, _ in places for level in (1, 2)]
        def bridges(reach: float) -> str:
            return "\n    ".join(
                '<polyline points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in piece) + '"/>'
                for piece in weave(shapes, reach)
            )

        # The middle of a bridge runs a little further than its edges, which hides the join.
        edges, middles = bridges(1.5 * strap), bridges(1.5 * strap + inner / 2)
        straps = f"{outlines}\n    {centres}\n    {cores}"
        # A metal strap is rounded like a rod: brighter towards its middle line.
        shine = lambda lines: (
            f'<g fill="none" stroke="#ffffff" stroke-linejoin="round">\n'
            f'    <g opacity="0.3" stroke-width="{width * 1.7}">{lines}</g>\n'
            f'    <g opacity="0.75" stroke-width="{width * 0.5}">{lines}</g>\n  </g>'
        )
        if spec.metallic:  # a soft shadow under the straps lifts them off the surface
            lines.append(
                f'<g fill="none" stroke="#000000" opacity="0.2" stroke-width="{strap}" stroke-linejoin="round" '
                f'transform="translate({width * 1.6} {width * 1.6})">\n    {straps}\n  </g>'
            )
        lines.append(f'<g fill="none" stroke="{band}" stroke-width="{inner}" stroke-linejoin="round">\n    {straps}\n  </g>')
        if spec.metallic:
            lines.append(shine(straps))
        lines += [
            f'<g fill="none" stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {edges}\n  </g>',
            f'<g fill="none" stroke="{band}" stroke-width="{inner}" stroke-linejoin="round" '
            f'stroke-linecap="{"butt" if spec.metallic else "round"}">\n    {middles}\n  </g>',
        ]
        if spec.metallic:
            lines.append(shine(middles))

    if spec.effect == "glazed":
        # Hand-made tiles: every piece a little lighter or darker than its neighbours, under a wavy shine.
        dice = random.Random(0)
        pieces = [petals(spec, x, y, r) for x, y, r, _ in places] + fillers
        pieces += [centre(spec, x, y, r, level) for x, y, r, _ in places for level in (1, 2)]
        tones = "".join(
            f'<polygon fill="{"#fff" if (tone := dice.uniform(-1, 1)) > 0 else "#000"}" fill-opacity="{abs(tone) * 0.22:.3f}" '
            f'points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in piece)}"/>'
            for piece in pieces
        )
        ground = f'<rect width="{w}" height="{h}" fill="{background}"/>'
        layers = [f'<g filter="url(#gloss)">\n  {ground}\n  ' + "\n  ".join(layers) + f"\n  <g>{tones}</g>\n  </g>"]
        if not lines:  # draw the lines again on top, so the shine does not wash them out
            straps = f"{outlines}\n    {centres}\n    {cores}"
            lines = [f'<g fill="none" stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {straps}\n  </g>']
    if spec.effect == "relief":
        # Carved look: the lines stand up from the surface, lit from the upper left.
        if not lines:
            straps = f"{outlines}\n    {centres}\n    {cores}"
            lines = [f'<g fill="none" stroke="{line}" stroke-width="{strap}" stroke-linejoin="round">\n    {straps}\n  </g>']
        lines = ['<g filter="url(#relief)">\n  ' + "\n  ".join(lines) + "\n  </g>"]
    layers += lines
    plain = background if background.startswith("#") else _mix(base, 255, 0.8)
    if spec.lantern:
        rx, ry, tiles = lanterns(spec)
        arc = f"A{rx:.2f},{ry:.2f} 0 0 "
        steps = ("M", arc + "0 ", "L", arc + "1 ", "L", arc + "0 ", arc + "0 ", "L", arc + "1 ", "L")
        shapes = [
            "".join(f"{step}{px:.2f},{py:.2f}" for step, (px, py) in zip(steps, outline))
            + f"{arc}0 {outline[0][0]:.2f},{outline[0][1]:.2f}Z"
            for _, outline in tiles
        ]
        if spec.lantern == "tiles":
            # A wide joint in the background colour, and every tile a different tone.
            cut = "".join(
                f'\n    <path fill-opacity="{(round(x / rx) + round(y / ry)) % 3 * 0.25}" d="{d}"/>'
                for ((x, y), _), d in zip(tiles, shapes)
            )
            layers.append(f'<g fill="#ffffff" stroke="{plain[:7]}" stroke-width="{rx * 0.16:.2f}" stroke-linejoin="round">{cut}\n  </g>')
        else:
            # A net of carved stone straps, raised above the tile work: a darker edge,
            # the stone itself, and a line of light along the middle.
            net = "".join(
                f'\n    <path stroke="{colour}" stroke-width="{rx * share:.2f}" d="{"".join(shapes)}"/>'
                for colour, share in ((_mix(STONE, 0, 0.4), 0.24), (STONE, 0.19), (_mix(STONE, 255, 0.6), 0.05))
            )
            layers.append(f'<g fill="none" filter="url(#lift)">{net}\n  </g>')
    if spec.fade:
        layers.append(f'<rect width="{w}" height="{h}" fill="url(#fade)"/>')
    defs = (_metal_defs(w, h, base) if spec.metallic else "") + _effect_defs(spec, plain[:7])
    if spec.frame:
        # One unit: move the star nearest the middle to the exact middle, then cut the pattern to the frame.
        # The pattern is scaled so the frame's sides pass through the centres of a ring of stars.
        x, y = min(((x, y) for x, y, r, _ in places if r == places[0][2]), key=lambda p: math.dist(p, (w / 2, h / 2)))
        radius = 0.46 * min(w, h)
        sides, turn = {"hexagon": (6, 90), "octagon": (8, 22.5), "circle": (0, 0)}[spec.frame]
        corners = [(w / 2 + radius * math.cos(math.radians(turn + i * 360 / sides)),
                    h / 2 + radius * math.sin(math.radians(turn + i * 360 / sides))) for i in range(sides)]
        reach = radius * math.cos(math.pi / sides) if sides else radius
        zoom = reach / (max(1, spec.density // 2) * 2 * places[0][2])
        shape = _polygon(corners)[:-2] if sides else f'<circle cx="{w / 2}" cy="{h / 2}" r="{radius:.1f}"'
        defs += f'<clipPath id="frame">{shape}/></clipPath>\n'
        layers = [
            f'<g clip-path="url(#frame)"><g transform="translate({w / 2} {h / 2}) scale({zoom:.4f}) translate({-x:.1f} {-y:.1f})">\n  ' + "\n  ".join(layers) + "\n  </g></g>",
            f'{shape} fill="none" stroke="{line}" stroke-width="{3 * spec.line.width}" stroke-linejoin="round"/>',
        ]

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">\n'
        f"  {'<defs>' + defs + '</defs>' if defs else ''}\n  "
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
