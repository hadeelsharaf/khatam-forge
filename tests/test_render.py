import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from patterns.geometry import build, curved_petals, gaps, lanterns, star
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
    stars = [p for p in polygons if len(p.get("points").split()) == 2 * spec.star.points]
    assert len(stars) >= len(polygons) / 4  # the rest are the small shapes in the gaps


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


@pytest.mark.parametrize("tiling, points, corners", [("hex", 12, 6), ("rhombic", 10, 3)])
def test_gaps_between_stars_are_filled_with_closed_shapes(tiling, points, corners):
    data = json.loads(EXAMPLES[0].read_text()) | {"tiling": tiling, "density": 3}
    data["star"] = {"points": points, "inner_ratio": 0.6}
    shapes = gaps(PatternSpec.model_validate(data))
    assert shapes
    assert {len(shape) for shape in shapes} == {corners}


def test_six_point_stars_leave_no_gaps_to_fill():
    assert gaps(PatternSpec.model_validate(json.loads(EXAMPLES[0].read_text()) | {"density": 3})) == []


def test_interlace_draws_one_strap_over_the_other_at_each_crossing():
    data = json.loads(EXAMPLES[0].read_text()) | {"density": 3}
    flat = render_svg(PatternSpec.model_validate(data | {"line": {"width": 2, "interlace": False}}))
    woven = ET.fromstring(render_svg(PatternSpec.model_validate(data | {"line": {"width": 2, "interlace": True}})))
    bridges = woven.findall(f".//{SVG}polyline")
    assert "<polyline" not in flat
    assert bridges
    assert all(len(b.get("points").split()) == 3 for b in bridges)


def test_one_colour_uses_only_shades_of_the_third_palette_colour():
    data = json.loads(EXAMPLES[0].read_text()) | {"palette": ["#ffffff", "#000000", "#1e3f8f", "#e0a526"]}
    svg = render_svg(PatternSpec.model_validate(data | {"one_colour": True}))
    assert "#e0a526" not in svg and "#000000" not in svg
    assert 'fill="#1e3f8f99"' in svg


def test_metallic_draws_metal_lines_and_still_renders():
    spec = PatternSpec.model_validate(json.loads(EXAMPLES[0].read_text()) | {"metallic": True})
    svg = render_svg(spec)
    assert 'stroke="url(#metal)"' in svg and "<circle" not in svg
    assert ET.fromstring(svg).find(f"{SVG}defs") is not None
    assert render_png(spec).startswith(b"\x89PNG")


@pytest.mark.parametrize("extra, mark", [
    ({"effect": "glazed"}, 'filter="url(#gloss)"'),
    ({"effect": "relief"}, 'filter="url(#relief)"'),
    ({"fade": "bottom"}, 'fill="url(#fade)"'),
    ({"fade": "right", "fade_after": 50}, 'x2="1" y2="0"><stop offset="0.125"'),
    ({"fade": "centre", "effect": "relief", "metallic": True}, 'fill="url(#fade)"'),
])
def test_effects_are_off_by_default_and_render_when_asked(extra, mark):
    data = json.loads(EXAMPLES[0].read_text()) | {"canvas": {"width": 300, "height": 300}}
    assert mark not in render_svg(PatternSpec.model_validate(data))
    spec = PatternSpec.model_validate(data | extra)
    svg = render_svg(spec)
    assert mark in svg
    ET.fromstring(svg)
    assert render_png(spec).startswith(b"\x89PNG")


@pytest.mark.parametrize("frame, border", [("hexagon", "<polygon"), ("octagon", "<polygon"), ("circle", "<circle")])
def test_frame_cuts_the_pattern_to_one_unit_with_a_border(frame, border):
    data = json.loads(EXAMPLES[0].read_text()) | {"canvas": {"width": 300, "height": 300}}
    assert "clip-path" not in render_svg(PatternSpec.model_validate(data))
    spec = PatternSpec.model_validate(data | {"frame": frame})
    svg = render_svg(spec)
    assert 'clip-path="url(#frame)"' in svg
    assert svg.rstrip().splitlines()[-2].strip().startswith(border)  # the border is drawn last, on top
    ET.fromstring(svg)
    assert render_png(spec).startswith(b"\x89PNG")


def test_arcs_draw_a_curved_petal_from_each_star_centre_to_each_tip():
    data = json.loads(EXAMPLES[0].read_text()) | {"canvas": {"width": 300, "height": 300}}  # 6-point stars
    assert "<path" not in render_svg(PatternSpec.model_validate(data))
    spec = PatternSpec.model_validate(data | {"arcs": True})
    radius, tips = curved_petals(spec, 0, 0, 10)
    assert radius == pytest.approx(10)  # for six petals the arcs have the star's own radius
    assert [round(math.hypot(x, y), 6) for x, y in tips] == [10] * 6
    flowers = ET.fromstring(render_svg(spec)).findall(f".//{SVG}path")
    assert len(flowers) == len(build(spec))
    assert all(f.get("d").count("A") == 12 for f in flowers)  # two arcs a petal
    assert render_png(spec).startswith(b"\x89PNG")


def test_lantern_cuts_the_pattern_into_tiles_that_meet_tip_to_side():
    data = json.loads(EXAMPLES[0].read_text()) | {"canvas": {"width": 300, "height": 300}}
    assert "<path" not in render_svg(PatternSpec.model_validate(data))
    spec = PatternSpec.model_validate(data | {"lantern": "tiles"})
    rx, ry, tiles = lanterns(spec)
    (x, y), outline = tiles[0]
    assert rx == 150 and ry < rx  # a tile is two stars wide, and squeezed in height
    assert len(outline) == 10
    assert outline[0][0] == x and outline[5][0] == x  # the top and bottom tips are on the centre line
    assert outline[5][1] - outline[0][1] == pytest.approx(4 * ry)  # a tip reaches the middle of the next row
    paths = ET.fromstring(render_svg(spec)).findall(f".//{SVG}path")
    assert len(paths) == len(tiles)
    assert all(p.get("d").count("A") == 6 and p.get("d").count("L") == 4 for p in paths)  # arcs joined by lines
    assert render_png(spec).startswith(b"\x89PNG")


def test_stone_lantern_draws_the_net_as_three_raised_strokes():
    data = json.loads(EXAMPLES[0].read_text()) | {"canvas": {"width": 300, "height": 300}}
    assert "lift" not in render_svg(PatternSpec.model_validate(data | {"lantern": "tiles"}))
    spec = PatternSpec.model_validate(data | {"lantern": "stone"})
    root = ET.fromstring(render_svg(spec))
    net = root.find(f".//{SVG}g[@filter='url(#lift)']")
    assert root.find(f".//{SVG}filter[@id='lift']") is not None
    widths = [float(p.get("stroke-width")) for p in net.findall(f"{SVG}path")]
    assert widths == sorted(widths, reverse=True) and len(widths) == 3  # edge, stone, line of light
    assert render_png(spec).startswith(b"\x89PNG")


def test_lines_only_draws_no_fill_colours():
    data = json.loads(EXAMPLES[0].read_text()) | {"palette": ["#eef0e4", "#606c38", "#aa1111", "#22bb22"]}
    assert "#aa1111" in render_svg(PatternSpec.model_validate(data))
    svg = render_svg(PatternSpec.model_validate(data | {"lines_only": True}))
    assert "#aa1111" not in svg and "#22bb22" not in svg and "#606c38" in svg
