import pytest
from pydantic import ValidationError

from patterns.spec import SIZES, PatternSpec

VALID = {
    "tiling": "square",
    "star": {"points": 8, "inner_ratio": 0.62},
    "line": {"width": 1.6, "interlace": False},
    "palette": ["#1f3a3d", "#c2a46b", "#b5735a"],
    "canvas": {"width": 1280, "height": 320},
}


def spec_with(**changes) -> dict:
    """A copy of VALID with some top-level or nested fields replaced."""
    data = {k: dict(v) if isinstance(v, dict) else v for k, v in VALID.items()}
    for key, value in changes.items():
        section, _, field = key.partition("__")
        if field:
            data[section][field] = value
        else:
            data[section] = value
    return data


def test_valid_spec_loads():
    spec = PatternSpec.model_validate(VALID)
    assert spec.star.points == 8
    assert spec.palette[0] == "#1f3a3d"


@pytest.mark.parametrize("tiling, points", [("square", 8), ("square", 16), ("hex", 6), ("hex", 12), ("rhombic", 10)])
def test_allowed_star_and_tiling_pairs(tiling, points):
    PatternSpec.model_validate(spec_with(tiling=tiling, star__points=points))


@pytest.mark.parametrize(
    "changes",
    [
        {"star__points": 7},
        {"star__points": 10},
        {"tiling": "triangle"},
        {"star__inner_ratio": 0.29},
        {"star__inner_ratio": 0.91},
        {"palette": ["blue", "#c2a46b"]},
        {"palette": ["#12345g", "#c2a46b"]},
        {"palette": ["#1f3a3d"]},
        {"line__width": 0},
        {"canvas__width": -5},
        {"tiling": "hex", "star__points": 8},
        {"tiling": "square", "star__points": 6},
        {"extra": "not allowed"},
    ],
)
def test_invalid_specs_are_rejected(changes):
    with pytest.raises(ValidationError):
        PatternSpec.model_validate(spec_with(**changes))


@pytest.mark.parametrize("size", SIZES)
def test_resized_keeps_the_design_and_scales_the_line(size):
    spec = PatternSpec.model_validate(VALID)  # 1280x320, line 1.6
    resized = PatternSpec.model_validate(spec.resized(size).model_dump())
    assert (resized.canvas.width, resized.canvas.height) == SIZES[size]
    assert resized.line.width == pytest.approx(1.6 * min(SIZES[size]) / 320)
    assert resized.star == spec.star and resized.palette == spec.palette
