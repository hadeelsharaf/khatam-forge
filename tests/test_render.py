import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from patterns.geometry import build, star
from patterns.render_png import render_png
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


def test_png_has_the_canvas_size():
    spec = PatternSpec.model_validate(json.loads(EXAMPLES[0].read_text()))
    png = render_png(spec)
    assert png.startswith(b"\x89PNG")
    width, height = int.from_bytes(png[16:20]), int.from_bytes(png[20:24])
    assert (width, height) == (spec.canvas.width, spec.canvas.height)


def test_higher_density_draws_more_stars():
    data = json.loads(EXAMPLES[0].read_text())
    sparse = build(PatternSpec.model_validate(data))
    dense = build(PatternSpec.model_validate(data | {"density": 6}))
    assert len(dense) > 2 * len(sparse)


def test_six_colour_palette_gives_each_shape_kind_a_colour():
    data = json.loads(EXAMPLES[0].read_text())  # a hex pattern
    palette = ["#ffffff", "#000000", "#110000", "#220000", "#330000", "#440000"]
    svg = render_svg(PatternSpec.model_validate(data | {"palette": palette}))
    assert all(f'fill="{colour}"' in svg for colour in palette if colour != "#000000")
