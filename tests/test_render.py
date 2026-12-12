import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from patterns.geometry import star
from patterns.render_svg import render_svg
from patterns.spec import PatternSpec

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.json"))
SVG = "{http://www.w3.org/2000/svg}"


def test_there_are_five_examples():
    assert len(EXAMPLES) == 5


def test_star_has_alternating_radii():
    vertices = star(0, 0, points=8, outer=10, inner_ratio=0.5)
    radii = [round(math.hypot(x, y), 6) for x, y in vertices]
    assert len(vertices) == 16
    assert radii[0::2] == [10] * 8
    assert radii[1::2] == [5] * 8


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_renders_to_valid_svg(path):
    spec = PatternSpec.model_validate(json.loads(path.read_text()))
    root = ET.fromstring(render_svg(spec))

    assert root.tag == f"{SVG}svg"
    assert root.get("width") == str(spec.canvas.width)
    polygons = root.findall(f".//{SVG}polygon")
    assert polygons
    assert all(len(p.get("points").split()) == 2 * spec.star.points for p in polygons)
