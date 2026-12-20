"""Theme critic: does a finished image keep the calm, spiritual mood of this art?

A model cannot score a feeling, so the feeling is split into checks it can answer.
"""

import base64
import json

from .text_to_spec import Complete

CHECKS = ("calm", "pattern_clear", "no_clutter", "colours", "clean")
PASS_FROM = 3  # every check must reach this score

SYSTEM = """You are a strict critic of decorative backgrounds built on Islamic geometric star patterns (khatam).
The images are meant for a calm, contemplative, spiritual mood, in a modern style: neon light on a dark background, or a pattern on a surface such as tile, wood or a soft sky.
Score each check from 1 (fails badly) to 5 (fully passes):
- calm: the mood is calm and peaceful, not aggressive, harsh or scary.
- pattern_clear: the star pattern is the main subject, and its stars and lines are whole and easy to read.
- no_clutter: no other lines, circuits or objects fight with the pattern.
- colours: the colours are soft and in harmony, with no harsh or muddy tones.
- clean: no faces, figures, text or signatures.
Reply with one JSON object only, no other text:
{"calm": 3, "pattern_clear": 3, "no_clutter": 3, "colours": 3, "clean": 5, "reason": "one short sentence"}"""


def judge(image: bytes, complete: Complete, mime: str = "image/png") -> tuple[bool, dict[str, int], str]:
    """Return whether the image passes, the score of each check, and the critic's reason."""
    url = f"data:{mime};base64,{base64.b64encode(image).decode()}"
    content = [{"type": "text", "text": "Judge this image."}, {"type": "image_url", "image_url": {"url": url}}]
    reply = complete(SYSTEM, [{"role": "user", "content": content}])
    data = json.loads(reply[reply.find("{") : reply.rfind("}") + 1])
    scores = {check: int(data[check]) for check in CHECKS}
    return min(scores.values()) >= PASS_FROM, scores, str(data.get("reason", ""))
