"""Photo to spec: the model looks at a tile photo and writes the JSON spec for it."""

import base64
from pathlib import Path

from patterns.spec import PatternSpec

from .text_to_spec import Complete, text_to_spec

INSTRUCTION = (
    "Write the spec for the star pattern in this photo. Count the points of the main star "
    "carefully, one by one. Use the photo's own three main colours, not the traditional lists."
)


def photo_to_spec(photo: Path, complete: Complete, retries: int = 1) -> tuple[PatternSpec | None, int]:
    """Return the spec (None if it is still invalid) and how many model calls it took."""
    kind = "png" if photo.suffix.lower() == ".png" else "jpeg"
    data = base64.b64encode(photo.read_bytes()).decode()
    content = [
        {"type": "text", "text": INSTRUCTION},
        {"type": "image_url", "image_url": {"url": f"data:image/{kind};base64,{data}"}},
    ]
    return text_to_spec(content, complete, retries)
