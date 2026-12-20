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


# Named palettes: colour name -> hex. The model's instructions and the neon workflow both read them.
# Traditional ones come from tilework and manuscripts; modern ones are background palettes chosen for this project.
TRADITIONAL_PALETTES = {
    "Persian (Isfahan, Timurid)": {"turquoise": "#1fa3a6", "lapis blue": "#1e3f8f", "saffron yellow": "#e0a526", "white": "#f4efe2", "black": "#1b1b1b"},
    "Ottoman Iznik": {"white": "#f7f3e8", "cobalt": "#1c4e9c", "turquoise": "#2aa5a0", "tomato red": "#c0392b", "emerald": "#1f7a4d"},
    "Moroccan zellige": {"white": "#f3ecdc", "black": "#1a1a1a", "green": "#2e7d4f", "blue": "#1f5fa8", "honey yellow": "#d9a441", "brown": "#7a4a2b"},
    "Mamluk and Andalusian": {"gold": "#c9a227", "lapis": "#1f3b73", "deep red": "#8c2f25", "ivory": "#efe6cf", "green": "#2f6b4f"},
}
MODERN_PALETTES = {
    "ocean": {"stone": "#aba394", "sand": "#d6cbbe", "mist": "#dce3ea", "sky": "#a9d0dc", "teal": "#0e8a92", "deep teal": "#0c4a52", "night teal": "#0a2a2e"},
    "sunset": {"night": "#0b1a33", "dusk blue": "#1f4e79", "haze": "#8a9baa", "peach": "#f3c79a", "orange": "#f08a3c"},
    "earthy": {"dark olive": "#2f3a30", "olive": "#4f5a45", "sage": "#7e9473", "mustard": "#c89a3c", "burnt orange": "#d9742b", "cream": "#e8dcc0"},
    "colorblock": {"charcoal": "#1e2226", "crimson": "#b23a4c", "teal": "#3e7f7d", "terracotta": "#c98159", "maroon": "#6b3a3a", "slate": "#4a535b", "sand": "#d9c08f"},
    "forest": {"olive": "#606c38", "dark forest green": "#283618", "cream": "#fefae0", "tan": "#dda15e", "burnt orange": "#bc6c25"},
    "golden": {"pale sage": "#ccd5ae", "light sage": "#e9edc9", "cream": "#fefae0", "wheat": "#faedcd", "tan": "#d4a373"},
    "meadow": {"dark green": "#386641", "leaf green": "#6a994e", "lime": "#a7c957", "cream": "#f2e8cf", "red": "#bc4749"},
    "latte": {"midnight blue": "#2c4459", "olive": "#606c38", "cream": "#fefae0", "latte": "#c3a582", "brown": "#774419"},
    "veggie": {"olive": "#606c38", "dark green": "#283618", "cream": "#fefae0", "tan": "#dda15e", "burnt orange": "#bc6c25", "caramel": "#c98850", "sand": "#d4a373"},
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
