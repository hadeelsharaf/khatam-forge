"""Spec to PNG: draw the SVG, then let resvg turn it into pixels at the canvas size."""

import resvg_py

from .render_svg import render_svg
from .spec import PatternSpec


def render_png(spec: PatternSpec) -> bytes:
    # The SVG has no text, so loading system fonts would only slow this down.
    return resvg_py.svg_to_bytes(svg_string=render_svg(spec), skip_system_fonts=True)
