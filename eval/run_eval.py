"""Text-to-pattern eval: valid-spec rate on 20 prompts, with an HTML gallery.

Usage: python eval/run_eval.py [model]
Writes eval/results/text_to_spec.html and prints the rates.
"""

import sys
from functools import partial
from html import escape
from pathlib import Path

from patterns.render_svg import render_svg
from vlm.client import DEFAULT_MODEL, complete
from vlm.text_to_spec import text_to_spec

PROMPTS = [
    "calm 8-point star, muted blues",
    "classic khatam in turquoise and gold, like a Persian tile",
    "bold 12-point star, deep red and cream",
    "delicate 6-point star, soft greens on white",
    "woven 8-point star with thick interlaced straps, dark teal and brass",
    "night sky: 12-point stars in silver on midnight blue",
    "desert sunset palette, sharp six-pointed stars",
    "a wide banner of 8-point stars for a website header, earthy tones",
    "tall narrow panel of 12-point stars, emerald and ivory",
    "very thin fine lines, 6-point stars, black on white",
    "Moroccan zellige feel: 8-point star in cobalt, white and yellow",
    "soft round 12-point stars, pastel pink and lilac",
    "sharp spiky 8-point stars, black and gold, dramatic",
    "interlaced 6-point stars, terracotta and sand",
    "a square tile with one calm 8-point star pattern, sage green",
    "Ottoman Iznik colours, 12-point star, interlaced",
    "minimal monochrome grey pattern of six-pointed stars",
    "festive, bright 8-point stars in orange, magenta and teal",
    "an old weathered stone look, 12-point stars, low contrast",
    "honeycomb-like pattern of 6-point stars in honey yellow and brown",
]

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>khatam-forge: text to pattern</title>
<style>
  body {{ font-family: system-ui, sans-serif; color: #2b2b3a; background: #fff; margin: 2rem; }}
  h1 {{ border-left: 12px solid #C8A8E9; padding-left: .6rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1rem; }}
  figure {{ margin: 0; padding: .8rem; border: 1px solid #B8D8F5; border-top: 8px solid #A7D3F0; border-radius: 8px; }}
  figure.failed {{ border-top-color: #FFD9C0; }}
  svg {{ width: 100%; height: auto; max-height: 300px; }}
  figcaption {{ font-size: .9rem; margin-top: .5rem; }}
  small {{ color: #6b6b80; }}
</style>
<h1>Text to pattern</h1>
<p>Model: {model}. Valid on the first try: {first}/{total}. Valid after one retry: {valid}/{total}.</p>
<div class="grid">
{cards}
</div>
"""


def card(prompt: str, spec, attempts: int) -> str:
    if spec is None:
        return f'<figure class="failed"><figcaption>{escape(prompt)}<br><small>no valid spec after {attempts} calls</small></figcaption></figure>'
    note = f"{spec.star.points}-point, {spec.tiling} grid, {attempts} call{'s' if attempts > 1 else ''}"
    return f"<figure>{render_svg(spec)}<figcaption>{escape(prompt)}<br><small>{note}</small></figcaption></figure>"


def main(model: str = DEFAULT_MODEL) -> None:
    results = []
    for prompt in PROMPTS:
        spec, attempts = text_to_spec(prompt, partial(complete, model=model))
        results.append((prompt, spec, attempts))
        print(f"{'ok  ' if spec else 'FAIL'} ({attempts}) {prompt}")

    total = len(results)
    first = sum(spec is not None and attempts == 1 for _, spec, attempts in results)
    valid = sum(spec is not None for _, spec, _ in results)
    out = Path(__file__).parent / "results" / "text_to_spec.html"
    out.parent.mkdir(exist_ok=True)
    cards = "\n".join(card(*result) for result in results)
    out.write_text(PAGE.format(model=escape(model), first=first, valid=valid, total=total, cards=cards), encoding="utf-8")
    print(f"valid on first try: {first}/{total}; valid after one retry: {valid}/{total}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
