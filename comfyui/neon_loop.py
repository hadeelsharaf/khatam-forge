"""Neon loop: ComfyUI paints the neon image, the theme critic keeps only the calm ones.

ComfyUI must be open. Run from the repo folder:
    .venv\\Scripts\\python comfyui\\neon_loop.py --want 2
Images that pass are saved in output/. Standard library only, plus this repo's own modules.
"""

import argparse
import json
import time
import urllib.parse
import urllib.request
import uuid
from functools import partial
from pathlib import Path

from patterns.render_png import render_png
from patterns.spec import MODERN_PALETTES, TRADITIONAL_PALETTES, PatternSpec
from vlm.client import complete
from vlm.theme_critic import judge

HERE = Path(__file__).parent
CRITIC = "openai/gpt-6-luna"
SAMPLER, LINES, PROMPT = "9", "7", "5"  # node ids in neon_lines.json
COLOURS = "cyan and magenta and purple"  # the colour words in the workflow's prompt
BLEND = "23"  # the node in surface.json that lays the pattern over the surface
GLOW = ("44", "45")  # the two colour nodes in neon_palette.json
SURFACES = {  # prompt words for surface.json, and how strongly the surface shows through the pattern
    "ceramic": ("glazed ceramic tile surface, glossy white glaze, fine crackle pattern, soft reflections, flat, top view", 0.75),
    "wood": ("light carved wood surface, fine wood grain, warm, flat, top view, texture", 0.75),
    "sky": ("bright light blue sky at midday, a few small fluffy white cumulus clouds, soft round edges, scattered, natural, realistic, photo background, sunny, calm, sky only", 1.0),
}


def glow_colours(palette: str, picks: list[str]) -> list[int]:
    """Two colours of a named palette, as numbers: the ones picked by name, or its two brightest."""
    palettes = TRADITIONAL_PALETTES | MODERN_PALETTES
    colours = next(colours for name, colours in palettes.items() if name.lower().startswith(palette.lower()))
    codes = [colours[pick] for pick in picks] or sorted(colours.values(), key=brightness)[-2:]
    return [int(code[1:], 16) for code in codes]


def brightness(code: str) -> int:
    return sum(int(code[i : i + 2], 16) for i in (1, 3, 5))


def upload(url: str, name: str, png: bytes) -> None:
    """Put the lines PNG in ComfyUI's input folder."""
    mark = uuid.uuid4().hex
    body = (
        f'--{mark}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'
        f'--{mark}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
        "Content-Type: image/png\r\n\r\n"
    ).encode() + png + f"\r\n--{mark}--\r\n".encode()
    headers = {"Content-Type": f"multipart/form-data; boundary={mark}"}
    urllib.request.urlopen(urllib.request.Request(f"{url}/upload/image", body, headers))


def paint(url: str, workflow: dict, seed: int) -> dict:
    """Run the workflow with this seed and return ComfyUI's record of the saved image."""
    workflow[SAMPLER]["inputs"]["seed"] = seed
    request = urllib.request.Request(f"{url}/prompt", json.dumps({"prompt": workflow}).encode())
    job = json.load(urllib.request.urlopen(request))["prompt_id"]
    while True:
        history = json.load(urllib.request.urlopen(f"{url}/history/{job}"))
        if job in history:
            return next(iter(history[job]["outputs"].values()))["images"][0]
        time.sleep(1)


def fetch(url: str, image: dict, **extra: str) -> bytes:
    return urllib.request.urlopen(f"{url}/view?{urllib.parse.urlencode(image | extra)}").read()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", nargs="?", default=HERE / "khatam_lines.json", type=Path, help="lines-only spec")
    parser.add_argument("--want", type=int, default=1, help="how many passing images to keep")
    parser.add_argument("--tries", type=int, default=8, help="the most images to paint")
    parser.add_argument("--seed", type=int, default=1, help="first seed; each try adds one")
    parser.add_argument("--palette", help='a named palette, like "meadow"; its exact colours are used')
    parser.add_argument("--glow", default="", help='two colour names from the palette, like "leaf green,cream"')
    parser.add_argument("--surface", choices=SURFACES, help="paint a surface under a coloured pattern, not neon")
    parser.add_argument("--colours", default=COLOURS, help='without --palette: colour words for the prompt, like "green and beige"')
    parser.add_argument("--url", default="http://127.0.0.1:8188", help="where ComfyUI listens")
    args = parser.parse_args()

    name = "surface.json" if args.surface else "neon_palette.json" if args.palette else "neon_lines.json"
    workflow = json.loads((HERE / name).read_text(encoding="utf-8"))
    if args.palette and not args.surface:
        picks = [pick.strip() for pick in args.glow.split(",") if pick.strip()]
        for node, colour in zip(GLOW, glow_colours(args.palette, picks)):
            workflow[node]["inputs"]["color"] = colour
    prompt = workflow[PROMPT]["inputs"]
    prompt["text"] = prompt["text"].replace(COLOURS, args.colours)
    if args.surface:
        words, workflow[BLEND]["inputs"]["blend_factor"] = SURFACES[args.surface]
        prompt["text"] = prompt["text"].replace("SURFACE", words)
    spec = PatternSpec.model_validate_json(args.spec.read_text(encoding="utf-8"))
    upload(args.url, workflow[LINES]["inputs"]["image"], render_png(spec))
    critic = partial(complete, model=CRITIC)
    out = Path("output")
    out.mkdir(exist_ok=True)
    kept = 0
    for seed in range(args.seed, args.seed + args.tries):
        image = paint(args.url, workflow, seed)
        try:  # the critic gets a small JPEG, which keeps the call cheap
            passed, scores, reason = judge(fetch(args.url, image, preview="jpeg;85"), critic, "image/jpeg")
        except (ValueError, KeyError):
            print(f"seed {seed}: the critic's reply could not be read")
            continue
        print(f"seed {seed}: {'pass' if passed else 'fail'} {scores} {reason}")
        if passed:
            (out / f"neon_{args.spec.stem}_{args.surface or args.palette or 'free'}_{seed}.png").write_bytes(fetch(args.url, image))
            kept += 1
            if kept == args.want:
                break
    print(f"kept {kept} of {args.want} wanted; see {out}/")


if __name__ == "__main__":
    main()
