"""Text to spec: the model writes a JSON spec from a sentence; pydantic checks it."""

import json
from collections.abc import Callable

from patterns.spec import PatternSpec

SYSTEM = f"""You design Islamic geometric star patterns.
Reply with one JSON object only, no other text. It must follow this JSON schema:

{json.dumps(PatternSpec.model_json_schema())}

Rules:
- "square" tiling draws only 8-point stars. "hex" tiling draws only 6 or 12-point stars.
- palette order is: background, line, star fill. Pick colours that fit the mood of the request.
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
