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
from patterns.spec import SIZES, PatternSpec

SYSTEM = f"""You design Islamic geometric star patterns.
Reply with one JSON object only, no other text. It must follow this JSON schema:

{json.dumps(PatternSpec.model_json_schema())}

Rules:
- "square" tiling draws 8 or 16-point stars, "hex" draws 6 or 12-point stars, "rhombic" draws 10-point stars.
- Give five or six palette colours, in this order: background, line, petals, centre stars,
  then one or two more petal colours. Neighbouring stars take the petal colours in turn.
- Take colours from traditional Islamic tilework and manuscripts, not modern or pastel tones.
  Choose the tradition that fits the request best and use its colours:
  - Persian (Isfahan, Timurid): turquoise #1fa3a6, lapis blue #1e3f8f, saffron yellow #e0a526, white #f4efe2, black #1b1b1b
  - Ottoman Iznik: white #f7f3e8, cobalt #1c4e9c, turquoise #2aa5a0, tomato red #c0392b, emerald #1f7a4d
  - Moroccan zellige: white #f3ecdc, black #1a1a1a, green #2e7d4f, blue #1f5fa8, honey yellow #d9a441, brown #7a4a2b
  - Mamluk and Andalusian: gold #c9a227, lapis #1f3b73, deep red #8c2f25, ivory #efe6cf, green #2f6b4f
  Modern background palettes. Use one only when the request names it, and then use only its colours:
  - ocean: stone #aba394, sand #d6cbbe, mist #dce3ea, sky #a9d0dc, teal #0e8a92, deep teal #0c4a52, night teal #0a2a2e
  - sunset: night #0b1a33, dusk blue #1f4e79, haze #8a9baa, peach #f3c79a, orange #f08a3c
  - earthy: dark olive #2f3a30, olive #4f5a45, sage #7e9473, mustard #c89a3c, burnt orange #d9742b, cream #e8dcc0
  - colorblock: charcoal #1e2226, crimson #b23a4c, teal #3e7f7d, terracotta #c98159, maroon #6b3a3a, slate #4a535b, sand #d9c08f
  - forest: olive #606c38, dark forest green #283618, cream #fefae0, tan #dda15e, burnt orange #bc6c25
  - golden: pale sage #ccd5ae, light sage #e9edc9, cream #fefae0, wheat #faedcd, tan #d4a373
  - meadow: dark green #386641, leaf green #6a994e, lime #a7c957, cream #f2e8cf, red #bc4749
  - latte: midnight blue #2c4459, olive #606c38, cream #fefae0, latte #c3a582, brown #774419
  - veggie: olive #606c38, dark green #283618, cream #fefae0, tan #dda15e, burnt orange #bc6c25, caramel #c98850, sand #d4a373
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
