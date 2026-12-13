"""Photo-to-pattern eval: compare models on the labelled images in eval/photos.

Usage: python eval/photo_eval.py [model ...]
Writes eval/results/photo_to_spec.html and prints accuracy, cost and time per model.
"""

import base64
import csv
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from html import escape
from pathlib import Path

from patterns.render_svg import render_svg
from vlm.client import DEFAULT_MODEL, FREE_MODEL, complete
from vlm.photo_to_spec import photo_to_spec

HERE = Path(__file__).parent
MODELS = [DEFAULT_MODEL, FREE_MODEL, "google/gemini-4-hydrogen"]

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>khatam-forge: photo to pattern</title>
<style>
  body {{ font-family: system-ui, sans-serif; color: #2b2b3a; background: #fff; margin: 2rem; }}
  h1 {{ border-left: 12px solid #C8A8E9; padding-left: .6rem; }}
  table {{ border-collapse: collapse; margin-bottom: 1.5rem; }}
  th, td {{ border: 1px solid #B8D8F5; padding: .4rem .7rem; text-align: left; vertical-align: top; }}
  th {{ background: #eaf4fc; }}
  img, svg {{ width: 150px; height: 150px; object-fit: cover; display: block; }}
  .ok {{ border-top: 6px solid #A7D3F0; }}
  .wrong {{ border-top: 6px solid #FFD9C0; background: #fff6ef; }}
  small {{ color: #6b6b80; }}
</style>
<h1>Photo to pattern</h1>
<p>Each model looks at the image and writes a spec; Python draws it. A cell is correct when the star points match the label.</p>
<table><tr><th>Model</th><th>Points correct</th><th>Real photos</th><th>Engine images</th><th>Interlace correct</th><th>Cost</th><th>Time per image</th></tr>
{summary}</table>
<table><tr><th>Image</th>{heads}</tr>
{rows}</table>
<p><small>Photo credits and licences are in eval/labels.csv.</small></p>
"""


def spent() -> float:
    """Total dollars used by the key so far, from OpenRouter."""
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}
    )
    return json.load(urllib.request.urlopen(request))["data"]["usage"]


def image_tag(photo: Path) -> str:
    kind = "png" if photo.suffix == ".png" else "jpeg"
    return f'<img src="data:image/{kind};base64,{base64.b64encode(photo.read_bytes()).decode()}">'


def cell(label: dict, spec) -> str:
    if spec is None:
        return '<td class="wrong">no valid spec</td>'
    ok = spec.star.points == int(label["points"])
    small = spec.model_copy(update={"canvas": spec.canvas.model_copy(update={"width": 300, "height": 300}), "density": 2})
    return f'<td class="{"ok" if ok else "wrong"}">{render_svg(small)}<small>{spec.star.points}-point</small></td>'


def main(models: list[str]) -> None:
    labels = list(csv.DictReader((HERE / "labels.csv").open(encoding="utf-8")))
    synthetic = [label["file"].startswith("synth") for label in labels]
    columns, summary = [], []
    for model in models:
        def read(label: dict):
            start = time.time()
            spec, _ = photo_to_spec(HERE / "photos" / label["file"], partial(complete, model=model))
            return spec, time.time() - start

        before = spent()
        with ThreadPoolExecutor(4) as pool:  # some models take over a minute per image
            specs, times = zip(*pool.map(read, labels))
        seconds = sum(times) / len(labels)
        time.sleep(5)  # give OpenRouter a moment to add up the cost
        cost = spent() - before
        right = [spec is not None and spec.star.points == int(label["points"]) for spec, label in zip(specs, labels)]
        woven = [spec is not None and str(spec.line.interlace).lower() == label["interlace"] for spec, label in zip(specs, labels)]
        real = sum(r for r, s in zip(right, synthetic) if not s)
        drawn = sum(r for r, s in zip(right, synthetic) if s)
        line = (f"{model}: points {sum(right)}/{len(labels)} (real {real}/{len(labels) - sum(synthetic)}, engine {drawn}/{sum(synthetic)}), "
                f"interlace {sum(w for w, s in zip(woven, synthetic) if s)}/{sum(synthetic)}, ${cost:.4f}, {seconds:.1f}s per image")
        print(line)
        summary.append(
            f"<tr><td>{escape(model)}</td><td>{sum(right)}/{len(labels)}</td><td>{real}/{len(labels) - sum(synthetic)}</td>"
            f"<td>{drawn}/{sum(synthetic)}</td><td>{sum(w for w, s in zip(woven, synthetic) if s)}/{sum(synthetic)}</td>"
            f"<td>${cost:.4f}</td><td>{seconds:.1f}s</td></tr>"
        )
        columns.append(specs)

    rows = "\n".join(
        f'<tr><td>{image_tag(HERE / "photos" / label["file"])}<small>{label["file"]}: {label["points"]}-point</small></td>'
        + "".join(cell(label, column[i]) for column in columns)
        + "</tr>"
        for i, label in enumerate(labels)
    )
    out = HERE / "results" / "photo_to_spec.html"
    heads = "".join(f"<th>{escape(model)}</th>" for model in models)
    out.write_text(PAGE.format(summary="\n".join(summary), heads=heads, rows=rows), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    main(sys.argv[1:] or MODELS)
