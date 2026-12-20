"""Text to spec: the model writes a JSON spec from a sentence; pydantic checks it.

Usage: python -m vlm.text_to_spec "calm khatam in turquoise and gold" [size ...]
Writes output/<size>.svg and .png for each size named (see SIZES in patterns/spec.py; default: all).
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path

from patterns.render_png import render_png
from patterns.render_svg import render_svg
from patterns.spec import MODERN_PALETTES, SIZES, TRADITIONAL_PALETTES, PatternSpec


def _palette_lines(palettes: dict[str, dict[str, str]]) -> str:
    return "\n".join(
        f"  - {name}: " + ", ".join(f"{colour} {code}" for colour, code in colours.items())
        for name, colours in palettes.items()
    )

SYSTEM = f"""You design Islamic geometric star patterns.
Reply with one JSON object only, no other text. It must follow this JSON schema:

{json.dumps(PatternSpec.model_json_schema())}

Rules:
- "square" tiling draws 8 or 16-point stars, "hex" draws 6 or 12-point stars, "rhombic" draws 10-point stars.
- Give five or six palette colours, in this order: background, line, petals, centre stars,
  then one or two more petal colours. Neighbouring stars take the petal colours in turn.
- Take colours from traditional Islamic tilework and manuscripts, not modern or pastel tones.
  Choose the tradition that fits the request best and use its colours:
{_palette_lines(TRADITIONAL_PALETTES)}
  Modern background palettes. Use one only when the request names it, and then use only its colours:
{_palette_lines(MODERN_PALETTES)}
  Every colour the request names must be in the palette, as its
  nearest shade from these traditions (gold means saffron, honey or gold, never black).
  Fill the other places with colours from the same tradition or named palette.
  Keep strong contrast between the line and the colours beside it.
- "khatam" means an 8-point star on the square tiling.
- When the request does not say how many points the star has, choose 8, 10, 12 or 16, never 6.
- Set "interlace" to true only when the request itself uses one of the words woven, interlaced,
  braided, knotted or straps. Otherwise it is false. A style name (girih, Ottoman, Moroccan), a
  finish (metallic, glazed, carved) or a word like rich, detailed, intricate or complex is not a
  request for woven lines.
- Set "arcs" to true only when the request asks for arcs, curves, curved or rounded petals, or
  flower-like stars. It adds curved petals that cross the straight lines, as in Moroccan work.
- "lantern" is null unless the request asks for it: "tiles" for lantern, arabesque or trellis tiles,
  or Moroccan tile shapes (the pattern is cut into lantern-shaped tiles with pale joints);
  "stone" for a carved stone net, stone straps or a stone lattice over the tiles, as on Moroccan mosque walls.
- "effect" is null unless the request asks for a finish: "glazed" for glazed, ceramic, shiny or
  hand-made tiles; "relief" for carved, raised, embossed or 3D lines.
- "fade" is null unless the request asks for room for text or a fading pattern: "top", "bottom",
  "left", "right" or "centre" is the part of the image that fades out. "fade_after" is the percent
  of the image that shows the pattern; the rest is plain background. When the request gives the
  size of the faded or empty part, use 100 minus that percent. When it gives no percent, use 60.
- "frame" is null unless the request asks for a single unit, motif, medallion, ornament, logo or
  icon, or names the shape: "hexagon", "octagon" or "circle". The pattern is then cut to that shape.
  Use a square canvas and density 2 with it, and a shape that fits the star: hexagon for 6 and 12
  points, octagon for 8 and 16, circle for 10.
- Set "metallic" to true only when the request asks for a metallic, metal, silver, chrome or steel look.
  It draws polished metal lines with highlights in shades of the third palette colour (use a grey
  there for silver), on a pale background.
- Set "one_colour" to true only when the request asks for one colour, a single colour or a
  monochrome design. Put that colour third in the palette; every part is then drawn in shades of it.
- Set "lines_only" to true only when the request asks for lines only, outlines, line art, a line
  drawing, or no fill. Only the lines are then drawn, in the second palette colour, on the
  background. Put the line colour the request names second, and a pale tint of it first.
- density is how many stars fit across the shorter side. Use 2 for a bold tile and
  4 to 6 for backgrounds, wallpapers and covers; when unsure, use 4.
- inner_ratio near 0.3 gives sharp, thin points; near 0.9 gives a soft, round star.
  Use wide stars, about 0.88, unless the request asks for sharp, thin, spiky or delicate points.
"""

# complete(system, messages) -> reply text. See vlm.client.complete.
Complete = Callable[[str, list[dict]], str]


def parse_spec(reply: str) -> PatternSpec:
    """Read the JSON object in a model reply, ignoring any text or code fence around it."""
    return PatternSpec.model_validate_json(reply[reply.find("{") : reply.rfind("}") + 1])


def text_to_spec(prompt: str | list, complete: Complete, retries: int = 1) -> tuple[PatternSpec | None, int]:
    """Return the spec (None if it is still invalid) and how many model calls it took."""
    messages = [{"role": "user", "content": prompt}]
    for attempt in range(1, retries + 2):
        reply = complete(SYSTEM, messages)
        try:
            return parse_spec(reply), attempt
        except ValueError as error:  # pydantic's ValidationError is a ValueError
            messages += [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": f"That spec is not valid:\n{error}\nReply with the corrected JSON object only."},
            ]
    return None, attempt


if __name__ == "__main__":
    from vlm.client import complete

    if len(sys.argv) < 2 or set(sys.argv[2:]) - set(SIZES):
        sys.exit(f'Usage: python -m vlm.text_to_spec "prompt" [size ...]\nSizes: {", ".join(SIZES)}')
    spec, _ = text_to_spec(sys.argv[1], complete)
    if spec is None:
        sys.exit("The model did not give a valid spec.")
    Path("output").mkdir(exist_ok=True)
    for size in sys.argv[2:] or SIZES:
        sized, path = spec.resized(size), Path("output") / f"{size}.svg"
        path.write_text(render_svg(sized))
        path.with_suffix(".png").write_bytes(render_png(sized))
        print(f"wrote {path} and .png")
