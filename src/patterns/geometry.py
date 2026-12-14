"""Pure geometry: star polygons placed on a grid, and the shapes in the gaps.

Each star's outer radius is half the grid spacing, so the points of
neighbouring stars touch. Where a point touches nothing, the star's two
lines carry on into the gap until they meet lines from other stars. This is
Hankin's "polygons in contact" method; it fills the gaps with small stars and kites.
"""

import math
from collections import defaultdict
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


def rhombic_grid(width: float, height: float, spacing: float) -> Iterator[Place]:
    """A grid whose two directions are 72 degrees apart, the fit for 10-point stars."""
    dx, dy = spacing * math.cos(math.radians(72)), spacing * math.sin(math.radians(72))
    for row in range(-1, int(height / dy) + 2):
        first = -int(row * dx / spacing) - 2
        for col in range(first, first + int(width / spacing) + 4):
            yield col * spacing + row * dx, row * dy, (col + row) % 2


GRIDS = {"square": square_grid, "hex": hex_grid, "rhombic": rhombic_grid}


def placements(spec: PatternSpec) -> list[tuple[float, float, float, int]]:
    """Centre, outer radius and colour group of every star, in canvas coordinates."""
    w, h = spec.canvas.width, spec.canvas.height
    spacing = min(w, h) / spec.density
    outer = spacing / 2
    places = [(x, y, outer, group) for x, y, group in GRIDS[spec.tiling](w, h, spacing)]
    if spec.tiling == "square":
        # Four stars leave a cross-shaped gap. A small star in the middle of it,
        # touching their diagonal points, turns the cross into a star.
        small = spacing * (math.sqrt(2) - 1) / 2
        places += [(x + outer, y + outer, small, 1) for x, y, _ in GRIDS["square"](w, h, spacing)]
    return places


def petals(spec: PatternSpec, x: float, y: float, r: float) -> Polygon:
    """The outline of one star."""
    return star(x, y, spec.star.points, r, spec.star.inner_ratio)


def centre(spec: PatternSpec, x: float, y: float, r: float, level: int = 1) -> Polygon:
    """A smaller star inside a star, turned so its tips meet the outer star's
    inner corners. Together they make a rosette: a centre star ringed by petals.
    Level 2 is the star nested inside the centre star, the core of the rosette."""
    ratio = spec.star.inner_ratio
    return star(x, y, spec.star.points, r * ratio**level, ratio, level * math.pi / spec.star.points)


def curved_petals(spec: PatternSpec, x: float, y: float, r: float) -> tuple[float, Polygon]:
    """Curved petals for a star, in the Moroccan way of mixing compass arcs with straight lines.

    Two circular arcs run from the centre to each star tip and make one petal.
    Returns the radius of those arcs and the tips. The radius is the one where
    neighbouring petals just touch at the centre.
    """
    n = spec.star.points
    return r / (2 * math.sin(math.pi / n)), star(x, y, n, r, 1)[::2]


def lanterns(spec: PatternSpec) -> tuple[float, float, list[tuple[Point, list[Point]]]]:
    """Moroccan lantern tiles that cover the canvas: each one's centre and outline points.

    Round tiles sit in rows, touching their neighbours, and every second row is
    moved half a step. Each tile also has a spike up and a spike down that fill
    the space between the tiles of the next row. So the outline is, from the
    top tip: an arc of a neighbour, a short straight shoulder, an arc of its
    own circle, a shoulder, an arc of a neighbour, and the same back up the
    other side. Everything is squeezed in height, so the arcs are parts of
    ellipses. Returns the two arc radii and the tiles; a tile is two stars wide.
    """
    w, h = spec.canvas.width, spec.canvas.height
    a = 2 * min(w, h) / spec.density  # tile width, also the row step before the squeeze
    r, squeeze = a / 2, 0.7
    ux, uy = r / math.hypot(r, a), a / math.hypot(r, a)  # direction from a tile to the one below right
    right = [(0, -a), (r - r * ux, -a + r * uy), (r * ux, -r * uy), (r * ux, r * uy), (r - r * ux, a - r * uy), (0, a)]
    outline = right + [(-x, y) for x, y in right[-2:0:-1]]
    tiles = []
    for row in range(-1, int(h / (a * squeeze)) + 2):
        for col in range(-1, int(w / a) + 2):
            cx, cy = col * a + (r if row % 2 else 0), row * a * squeeze
            tiles.append(((cx, cy), [(cx + x, cy + y * squeeze) for x, y in outline]))
    return r, r * squeeze, tiles


def build(spec: PatternSpec) -> list[Polygon]:
    """All star outlines for a spec."""
    return [petals(spec, x, y, r) for x, y, r, _ in placements(spec)]


def free_tips(spec: PatternSpec) -> list[int]:
    """Which star points (counted from the one pointing right) touch no neighbour."""
    n = spec.star.points
    if spec.tiling == "square":
        return []  # the small star already fills the gap
    if spec.tiling == "rhombic":
        return [i for i in range(n) if i not in (0, 2, 5, 7)]
    return [i for i in range(n) if i % (n // 6)]  # hex: six neighbours


def _meet(a, b) -> tuple[float, Point] | None:
    """Where two rays (origin, direction) cross, with the summed distance to get there."""
    (ax, ay), (adx, ady) = a
    (bx, by), (bdx, bdy) = b
    cross = adx * bdy - ady * bdx
    if abs(cross) < 1e-9:
        return None
    t = ((bx - ax) * bdy - (by - ay) * bdx) / cross
    u = ((bx - ax) * ady - (by - ay) * adx) / cross
    if t < 1e-6 or u < 1e-6:
        return None
    return t + u, (ax + t * adx, ay + t * ady)


def gaps(spec: PatternSpec) -> list[Polygon]:
    """The shapes drawn in the gaps between stars.

    Each free star point sends out two rays, the continuations of the star's
    own lines. Rays are paired shortest meeting first; walking from point to
    meeting to point closes each shape.
    """
    places = placements(spec)
    if not places:
        return []
    reach = 2.5 * places[0][2]
    rays = []  # rays 2k and 2k+1 leave the same star point
    for x, y, r, _ in places:
        outline = petals(spec, x, y, r)
        for i in free_tips(spec):
            tip = outline[2 * i]
            for corner in (outline[2 * i - 1], outline[(2 * i + 1) % len(outline)]):
                length = math.dist(tip, corner)
                rays.append((tip, ((tip[0] - corner[0]) / length, (tip[1] - corner[1]) / length)))

    cells: dict[tuple[int, int], list[int]] = {}
    for index, (origin, _) in enumerate(rays):
        cells.setdefault((int(origin[0] // reach), int(origin[1] // reach)), []).append(index)
    meetings = []
    for a, (origin, _) in enumerate(rays):
        cx, cy = int(origin[0] // reach), int(origin[1] // reach)
        for b in (b for i in (-1, 0, 1) for j in (-1, 0, 1) for b in cells.get((cx + i, cy + j), [])):
            if b > a and b // 2 != a // 2 and (met := _meet(rays[a], rays[b])) and met[0] < reach:
                meetings.append((met[0], a, b, met[1]))

    partner: dict[int, tuple[int, Point]] = {}
    for _, a, b, point in sorted(meetings):
        if a not in partner and b not in partner:
            partner[a], partner[b] = (b, point), (a, point)

    shapes, used = [], set()
    for start in range(len(rays)):
        shape, ray = [], start
        while ray in partner and ray not in used:
            used.add(ray)
            other, point = partner[ray]
            used.add(other)
            shape += [rays[ray][0], point]
            ray = other ^ 1  # the other ray leaving the star point we arrived at
        if ray == start and len(shape) >= 6:
            # The rhombic gaps are lopsided, so lines that meet inside them bend
            # at odd angles. A plain triangle between the three points is cleaner.
            shapes.append(shape[::2] if spec.tiling == "rhombic" else shape)
    return shapes


def weave(shapes: list[Polygon], reach: float) -> list[Polygon]:
    """Short pieces of line, one per crossing, to draw on top of everything else.

    Where four lines meet, two straps cross: opposite lines belong to the same
    strap. Following each strap from crossing to crossing, it goes over, then
    under, then over. The pieces returned are the "over" parts.
    """
    def key(p: Point) -> tuple[int, int]:
        return round(p[0] * 2), round(p[1] * 2)

    segments = [(a, b) for s in shapes for a, b in zip(s, s[1:] + s[:1]) if key(a) != key(b)]
    at = defaultdict(list)  # vertex -> the segments that end there
    for i, (a, b) in enumerate(segments):
        at[key(a)].append(i)
        at[key(b)].append(i)

    def far(i: int, k: tuple[int, int]) -> Point:
        a, b = segments[i]
        return b if key(a) == k else a

    def near(i: int, k: tuple[int, int]) -> Point:
        a, b = segments[i]
        return a if key(a) == k else b

    strap = {}  # (crossing, segment) -> 0 or 1, which of the two straps it is part of
    for k, here in at.items():
        if len(here) == 4:
            x, y = near(here[0], k)
            here.sort(key=lambda i: math.atan2(far(i, k)[1] - y, far(i, k)[0] - x))
            strap.update({(k, i): position % 2 for position, i in enumerate(here)})

    def next_crossing(k, i):
        """Follow a line round plain corners until it reaches another crossing."""
        for _ in range(len(segments)):
            k = key(far(i, k))
            if len(at[k]) == 4:
                return k, i
            if len(at[k]) != 2:
                return None
            i = at[k][0] if at[k][1] == i else at[k][1]

    over = {}  # crossing -> the strap on top
    for start in (k for k, here in at.items() if len(here) == 4):
        if start in over:
            continue
        over[start] = 0
        todo = [start]
        while todo:
            k = todo.pop()
            for i in at[k]:
                found = next_crossing(k, i)
                if found and found[0] not in over:
                    on_top = strap[k, i] == over[k]
                    over[found[0]] = strap[found] ^ 1 if on_top else strap[found]
                    todo.append(found[0])

    pieces = []
    for k, top in over.items():
        ends = []
        for i in (i for i in at[k] if strap[k, i] == top):
            (x, y), (fx, fy) = near(i, k), far(i, k)
            share = min(reach / math.dist((x, y), (fx, fy)), 0.45)
            ends.append((x + (fx - x) * share, y + (fy - y) * share))
        pieces.append([ends[0], near(at[k][0], k), ends[1]])
    return pieces
