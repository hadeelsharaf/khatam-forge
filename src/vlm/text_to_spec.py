"""Text to spec: the model writes a JSON spec from a sentence; pydantic checks it."""

import json
from collections.abc import Callable

from patterns.spec import PatternSpec

SYSTEM = f"""You design Islamic geometric star patterns.
Reply with one JSON object only, no other text. It must follow this JSON schema:

{json.dumps(PatternSpec.model_json_schema())}

Rules:
- "square" tiling draws only 8-point stars. "hex" tiling draws only 6 or 12-point stars.
- Give exactly three palette colours, in this order: background, line, star fill.
- Take colours from traditional Islamic tilework and manuscripts, not modern or pastel tones.
  Choose the tradition that fits the request best and use its colours:
  - Persian (Isfahan, Timurid): turquoise #1fa3a6, lapis blue #1e3f8f, saffron yellow #e0a526, white #f4efe2, black #1b1b1b
  - Ottoman Iznik: white #f7f3e8, cobalt #1c4e9c, turquoise #2aa5a0, tomato red #c0392b, emerald #1f7a4d
  - Moroccan zellige: white #f3ecdc, black #1a1a1a, green #2e7d4f, blue #1f5fa8, honey yellow #d9a441, brown #7a4a2b
  - Mamluk and Andalusian: gold #c9a227, lapis #1f3b73, deep red #8c2f25, ivory #efe6cf, green #2f6b4f
  Every colour the request names must be in the palette, as its
  nearest shade from these traditions (gold means saffron, honey or gold, never black).
  Add a colour the request did not name only when fewer than three are named.
  Keep strong contrast between the line and both other colours.
- "khatam" means an 8-point star on the square tiling.
- inner_ratio near 0.3 gives sharp, thin points; near 0.9 gives a soft, round star.
"""

# complete(system, messages) -> reply text. See vlm.client.complete.
Complete = Callable[[str, list[dict]], str]


def parse_spec(reply: str) -> PatternSpec:
    """Read the JSON object in a model reply, ignoring any text or code fence around it."""
    return PatternSpec.model_validate_json(reply[reply.find("{") : reply.rfind("}") + 1])


def text_to_spec(prompt: str, complete: Complete, retries: int = 1) -> tuple[PatternSpec | None, int]:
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
