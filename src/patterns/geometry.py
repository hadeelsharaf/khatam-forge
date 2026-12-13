"""Pure geometry: star polygons placed on square or hexagonal grids.

Each star's outer radius is half the grid spacing, so the points of
neighbouring stars touch and the gaps between them form the secondary shapes.
"""

import math
from collections.abc import Iterator

from .spec import PatternSpec

Point = tuple[float, float]
Polygon = list[Point]


def star(cx: float, cy: float, points: int, outer: float, inner_ratio: float) -> Polygon:
    """A star with `points` tips, alternating outer and inner vertices."""
    step = math.pi / points
    vertices = []
    for i in range(2 * points):
        r = outer if i % 2 == 0 else outer * inner_ratio
        vertices.append((cx + r * math.cos(i * step), cy + r * math.sin(i * step)))
    return vertices


def square_grid(width: float, height: float, spacing: float) -> Iterator[Point]:
    """Cell centres of a square grid, one extra ring so edges are covered."""
    for row in range(-1, int(height / spacing) + 2):
        for col in range(-1, int(width / spacing) + 2):
            yield col * spacing, row * spacing


def hex_grid(width: float, height: float, spacing: float) -> Iterator[Point]:
    """Centres of a triangular lattice: every point has 6 neighbours at `spacing`."""
    row_height = spacing * math.sqrt(3) / 2
    for row in range(-1, int(height / row_height) + 2):
        offset = spacing / 2 if row % 2 else 0.0
        for col in range(-1, int(width / spacing) + 2):
            yield col * spacing + offset, row * row_height


def build(spec: PatternSpec) -> list[Polygon]:
    """All star polygons for a spec, in canvas coordinates."""
    w, h = spec.canvas.width, spec.canvas.height
    spacing = min(w, h) / spec.density
    grid = square_grid if spec.tiling == "square" else hex_grid
    outer = spacing / 2
    stars = [
        star(x, y, spec.star.points, outer, spec.star.inner_ratio)
        for x, y in grid(w, h, spacing)
    ]
    if spec.tiling == "square":
        # Four stars leave a cross-shaped gap. A small star in the middle of it,
        # touching their diagonal points, turns the cross into a star.
        small = spacing * (math.sqrt(2) - 1) / 2
        stars += [
            star(x + outer, y + outer, spec.star.points, small, spec.star.inner_ratio)
            for x, y in grid(w, h, spacing)
        ]
    return stars
