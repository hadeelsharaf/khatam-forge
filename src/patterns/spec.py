"""The pattern spec: a small JSON design that a model (or a person) writes."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# The 8-digit form ends with two digits of opacity.
HexColor = Annotated[str, Field(pattern=r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")]

# Which star sizes each grid can draw.
STARS_PER_TILING = {"square": {8, 16}, "hex": {6, 12}, "rhombic": {10}}

# Output sizes in pixels (width, height). Sources are listed in docs/ARCHITECTURE.md.
SIZES = {
    "phone": (1080, 2400),
    "desktop": (3840, 2160),
    "story": (1080, 1920),
    "instagram_post": (1080, 1350),
    "square_post": (1080, 1080),
    "facebook_cover": (1702, 630),
    "tumblr_header": (3000, 1055),
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Star(Strict):
    points: Literal[6, 8, 10, 12, 16]
    inner_ratio: float = Field(ge=0.3, le=0.9)


class Line(Strict):
    width: float = Field(gt=0, le=20)
    interlace: bool = False


class Canvas(Strict):
    width: int = Field(gt=0, le=8000)
    height: int = Field(gt=0, le=8000)


class PatternSpec(Strict):
    tiling: Literal["square", "hex", "rhombic"]
    star: Star
    line: Line
    palette: list[HexColor] = Field(min_length=2, max_length=6)
    canvas: Canvas
    density: int = Field(default=2, ge=1, le=12)  # stars across the shorter side
    arcs: bool = False  # curved petals: circular arcs from each star's centre to its tips, across the straight lines
    # Moroccan lantern shapes over the pattern: flat "tiles" with pale joints, or a raised "stone" strap net
    lantern: Literal["tiles", "stone"] | None = None
    one_colour: bool = False  # draw everything as shades of the third palette colour
    lines_only: bool = False  # no fills: only the lines, in the second palette colour, on the background
    effect: Literal["glazed", "relief"] | None = None  # a finish: hand-made tiles, or carved lines
    fade: Literal["top", "bottom", "left", "right", "centre"] | None = None  # where the pattern fades out, to leave room for text
    fade_after: int = Field(default=60, ge=0, le=90)  # percent of the image that shows the pattern; past it only the background is left
    frame: Literal["hexagon", "octagon", "circle"] | None = None  # draw one unit: the pattern cut to this shape
    metallic: bool = False  # polished metal lines with highlights, in shades of the third palette colour

    @model_validator(mode="after")
    def star_fits_tiling(self) -> "PatternSpec":
        allowed = STARS_PER_TILING[self.tiling]
        if self.star.points not in allowed:
            raise ValueError(
                f"{self.star.points}-point stars need a different grid; "
                f"{self.tiling} allows {sorted(allowed)}"
            )
        return self

    def shaded(self) -> "PatternSpec":
        """The same design in one colour: a pale background, a solid line, and
        fills that are the same colour at different levels of transparency."""
        base = self.palette[min(2, len(self.palette) - 1)].lstrip("#")[:6]
        if len(base) == 3:
            base = "".join(2 * digit for digit in base)
        pale = "".join(f"{round(255 - (255 - int(base[i : i + 2], 16)) * 0.12):02x}" for i in (0, 2, 4))
        palette = [f"#{pale}", f"#{base}"] + [f"#{base}{alpha}" for alpha in ("99", "40", "66", "cc")]
        return self.model_copy(update={"palette": palette, "one_colour": False})

    def resized(self, size: str) -> "PatternSpec":
        """The same design on a named size from SIZES; the line keeps its relative thickness."""
        width, height = SIZES[size]
        scale = min(width, height) / min(self.canvas.width, self.canvas.height)
        return self.model_copy(update={
            "canvas": Canvas(width=width, height=height),
            "line": self.line.model_copy(update={"width": min(self.line.width * scale, 20)}),
        })
