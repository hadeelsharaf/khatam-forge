"""Pure geometry: star polygons placed on square or hexagonal grids.

Each star's outer radius is half the grid spacing, so the points of
neighbouring stars touch and the gaps between them form the secondary shapes.
"""

import math
from collections.abc import Iterator

from .spec import PatternSpec

Point = tuple[float, float]
Polygon = list[Point]


def star(cx: float, cy: float, points: int, outer: float, inner_ratio: float, turn: float = 0.0) -> Polygon:
    """A star with `points` tips, alternating outer and inner vertices, turned by `turn` radians."""
    step = math.pi / points
    vertices = []
    for i in range(2 * points):
        r = outer if i % 2 == 0 else outer * inner_ratio
        vertices.append((cx + r * math.cos(i * step + turn), cy + r * math.sin(i * step + turn)))
    return vertices


Place = tuple[float, float, int]  # x, y and a colour group


def square_grid(width: float, height: float, spacing: float) -> Iterator[Place]:
    """Cell centres of a square grid, one extra ring so edges are covered."""
    for row in range(-1, int(height / spacing) + 2):
        for col in range(-1, int(width / spacing) + 2):
            yield col * spacing, row * spacing, 0


def hex_grid(width: float, height: float, spacing: float) -> Iterator[Place]:
    """Centres of a triangular lattice: every point has 6 neighbours at `spacing`.

    The colour group (0, 1 or 2) is never the same for two neighbours.
    """
    row_height = spacing * math.sqrt(3) / 2
    for row in range(-1, int(height / row_height) + 2):
        offset = spacing / 2 if row % 2 else 0.0
        for col in range(-1, int(width / spacing) + 2):
            yield col * spacing + offset, row * row_height, (col - row // 2 - row) % 3


def placements(spec: PatternSpec) -> list[tuple[float, float, float, int]]:
    """Centre, outer radius and colour group of every star, in canvas coordinates."""
    w, h = spec.canvas.width, spec.canvas.height
    spacing = min(w, h) / spec.density
    grid = square_grid if spec.tiling == "square" else hex_grid
    outer = spacing / 2
    places = [(x, y, outer, group) for x, y, group in grid(w, h, spacing)]
    if spec.tiling == "square":
        # Four stars leave a cross-shaped gap. A small star in the middle of it,
        # touching their diagonal points, turns the cross into a star.
        small = spacing * (math.sqrt(2) - 1) / 2
        places += [(x + outer, y + outer, small, 1) for x, y, _ in grid(w, h, spacing)]
    return places


def petals(spec: PatternSpec, x: float, y: float, r: float) -> Polygon:
    """The outline of one star."""
    return star(x, y, spec.star.points, r, spec.star.inner_ratio)


def centre(spec: PatternSpec, x: float, y: float, r: float) -> Polygon:
    """A smaller star inside a star, turned so its tips meet the outer star's
    inner corners. Together they make a rosette: a centre star ringed by petals."""
    ratio = spec.star.inner_ratio
    return star(x, y, spec.star.points, r * ratio, ratio, math.pi / spec.star.points)


def build(spec: PatternSpec) -> list[Polygon]:
    """All star outlines for a spec."""
    return [petals(spec, x, y, r) for x, y, r, _ in placements(spec)]
