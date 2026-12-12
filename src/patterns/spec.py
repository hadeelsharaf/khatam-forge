"""The pattern spec: a small JSON design that a model (or a person) writes."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

HexColor = Annotated[str, Field(pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$")]

# Which star sizes each grid can draw.
STARS_PER_TILING = {"square": {8}, "hex": {6, 12}}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Star(Strict):
    points: Literal[6, 8, 12]
    inner_ratio: float = Field(ge=0.3, le=0.9)


class Line(Strict):
    width: float = Field(gt=0, le=20)
    interlace: bool = False


class Canvas(Strict):
    width: int = Field(gt=0, le=8000)
    height: int = Field(gt=0, le=8000)


class PatternSpec(Strict):
    tiling: Literal["square", "hex"]
    star: Star
    line: Line
    palette: list[HexColor] = Field(min_length=2, max_length=6)
    canvas: Canvas

    @model_validator(mode="after")
    def star_fits_tiling(self) -> "PatternSpec":
        allowed = STARS_PER_TILING[self.tiling]
        if self.star.points not in allowed:
            raise ValueError(
                f"{self.star.points}-point stars need a different grid; "
                f"{self.tiling} allows {sorted(allowed)}"
            )
        return self
