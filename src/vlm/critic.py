"""Critic loop: a second model scores the drawn pattern and suggests a better spec.

Use a different model than the one that wrote the spec, so it does not just approve its own work.
"""

import base64
import json

from patterns.render_png import render_png
from patterns.spec import Canvas, PatternSpec

from .text_to_spec import SYSTEM as SPEC_RULES
from .text_to_spec import Complete

SYSTEM = f"""You are a strict critic of Islamic geometric star patterns.
You get a request, the JSON spec that was written for it, and the image drawn from that spec.
Score the image from 1 (poor) to 10 (excellent): does it give what the request asks for, and is it
balanced, clear and pleasant to look at? Then write a better spec, changing only what will raise the score.
Reply with one JSON object only, no other text:
{{"score": 7, "reason": "one short sentence", "spec": {{...}}}}
Set "spec" to null when nothing should change. Keep the canvas as it is.

The rules the spec must follow:

{SPEC_RULES}"""

Round = tuple[PatternSpec, int, str]  # the spec, its score and the critic's reason


def critique(request: str, spec: PatternSpec, complete: Complete) -> tuple[int, str, PatternSpec | None]:
    """Score the pattern drawn from the spec. Also return a better spec, or None to keep this one."""
    scale = 512 / min(spec.canvas.width, spec.canvas.height)  # a small image keeps the call cheap
    small = spec.model_copy(update={
        "canvas": Canvas(width=round(spec.canvas.width * scale), height=round(spec.canvas.height * scale)),
        "line": spec.line.model_copy(update={"width": spec.line.width * scale}),
    })
    image = base64.b64encode(render_png(small)).decode()
    content = [
        {"type": "text", "text": f"Request: {request}\nSpec: {spec.model_dump_json()}"},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image}"}},
    ]
    reply = complete(SYSTEM, [{"role": "user", "content": content}])
    data = json.loads(reply[reply.find("{") : reply.rfind("}") + 1])
    try:
        better = PatternSpec.model_validate(data["spec"] | {"canvas": spec.canvas.model_dump()})
    except (TypeError, ValueError):  # no spec, or one that is not valid: keep the current one
        better = None
    return int(data["score"]), str(data.get("reason", "")), better


def refine(request: str, spec: PatternSpec, complete: Complete, rounds: int = 3) -> list[Round]:
    """Let the critic change the spec up to `rounds` times. Returns every version with its score."""
    history: list[Round] = []
    while True:
        try:
            score, reason, better = critique(request, spec, complete)
        except (ValueError, KeyError):  # the critic's reply could not be read
            return history
        history.append((spec, score, reason))
        if better in (None, spec) or len(history) > rounds:
            return history
        spec = better
