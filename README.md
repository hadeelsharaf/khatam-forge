# khatam-forge

Islamic geometric pattern generator. A vision-language model (VLM) chooses the design as a small JSON spec, and Python draws clean SVG and PNG from it. The model never writes SVG.

<p align="center"><img src="docs/demo.svg" width="720" alt="Demo: five text prompts, each followed by the pattern the tool drew for it"></p>

Each pattern in the demo is what the default model chose for the prompt shown above it.

## How it works

1. You write a sentence, or give a photo of a tile.
2. A model turns it into a small JSON spec: the grid, the star, the lines, the colours and the finish.
3. Python checks the spec and draws it as SVG and PNG, in sizes for phones, desktops and social posts.
4. If you want, a second model scores the image and improves the spec, up to three times.

Because the model only chooses and Python draws, every line is exact and the same spec always gives the same image. See `PLAN.md` for the plan and `docs/ARCHITECTURE.md` for how the code is built.

## Examples

All of these were drawn by this tool.

<table>
  <tr>
    <td align="center"><img src="docs/gallery/01_colours_12.png" width="240" alt="12-point stars, ocean palette"><br>12-point stars, ocean palette</td>
    <td align="center"><img src="docs/gallery/02_woven_8.png" width="240" alt="Woven 8-point, sunset palette"><br>Woven 8-point, sunset palette</td>
    <td align="center"><img src="docs/gallery/03_woven_6.png" width="240" alt="Woven 6-point, Persian colours"><br>Woven 6-point, Persian colours</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/gallery/04_star_16.png" width="240" alt="16-point stars, latte palette"><br>16-point stars, latte palette</td>
    <td align="center"><img src="docs/gallery/05_one_colour.png" width="240" alt="One colour"><br>One colour</td>
    <td align="center"><img src="docs/gallery/06_metallic.png" width="240" alt="Metallic olive"><br>Metallic olive</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/gallery/07_glazed.png" width="240" alt="Glazed tiles"><br>Glazed tiles</td>
    <td align="center"><img src="docs/gallery/08_relief.png" width="240" alt="Carved relief"><br>Carved relief</td>
    <td align="center"><img src="docs/gallery/09_fade.png" width="240" alt="Fade for text"><br>Fade for text</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/gallery/10_curved_petals.png" width="240" alt="Carved unit with curved petals"><br>Carved unit with curved petals</td>
    <td align="center"><img src="docs/gallery/11_lantern_tiles.png" width="240" alt="Lantern tiles in one colour"><br>Lantern tiles in one colour</td>
    <td align="center"><img src="docs/gallery/12_stone_net.png" width="240" alt="Carved stone net over blue tiles"><br>Carved stone net over blue tiles</td>
  </tr>
</table>

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
python -m patterns.render_svg examples   # renders every examples/*.json to SVG
pytest
```

To use a model, copy `.env.example` to `.env` and put your OpenRouter key in it. The `.env` file is ignored by git.

## Make a pattern

From a text prompt. This writes an SVG and a PNG for every output size to the `output` folder:

```powershell
python -m vlm.text_to_spec "classic khatam in turquoise and gold, like a Persian tile"
```

Add size names after the prompt to write only those sizes, for example `phone desktop`.

From a photo of a tile, in Python:

```python
from pathlib import Path
from vlm.client import complete
from vlm.photo_to_spec import photo_to_spec

spec, attempts = photo_to_spec(Path("my_tile.jpg"), complete)
```

## What you can ask for

- **Stars:** 6, 8, 10, 12 or 16 points. When you do not name a number, the model picks 8 or more. Stars are wide by default; ask for "sharp" or "thin" points to get narrow ones. The gaps between stars are filled with small stars and kites, and every star is drawn as a rosette with a centre star and a core.
- **Woven straps:** ask for "interlaced" or "woven" lines. The lines become wide straps that pass over and under each other. Lines are plain unless you ask for this.
- **Curved petals:** say "curved petals" or "with arcs". Every star gets a flower of curved petals drawn with circular arcs, from its centre to its points. The arcs cross the straight lines, as in Moroccan work.
- **Lantern tiles:** say "lantern tiles" or "Moroccan tile shapes". The pattern is cut into lantern-shaped tiles, the Moroccan shape made of arcs joined by short straight lines. Each tile has its own tone, with a wide pale joint between tiles.
- **Stone net:** say "carved stone net" or "stone straps". The same lantern net is drawn as raised straps of pale stone with a soft shadow, over the tile work, as on Moroccan mosque walls.
- **Colours:** up to six colours, one for each kind of shape. Name your own colours, a tradition (Persian, Ottoman Iznik, Moroccan zellige, Mamluk) or a named palette: `ocean`, `sunset`, `earthy`, `colorblock`, `forest`, `golden`, `meadow`, `latte`, `veggie`.
- **One colour:** say "in one colour" and name the colour. Every part is then a shade of it, at different levels of transparency.
- **Lines only:** say "lines only", "outlines" or "no fill" and name the line colour, for example "olive lines only". No shape is filled. You get the line work alone on a pale background.
- **Metallic:** say "metallic" and name a colour, for example "metallic olive". The lines turn to polished metal in that colour, with highlights, on a pale background.
- **Glazed tiles:** say "glazed" or "ceramic". Every piece gets its own tone and a soft shine, like hand-made tiles.
- **Carved relief:** say "carved" or "raised". The lines stand up from the surface with light and shadow.
- **Fade:** say "leave room for text at the bottom" (or top, left, right or centre), and how much of the image keeps the pattern, for example "fade to the right, 60% empty". See "How fading works" below.
- **Single unit:** say "a single hexagon unit" (or octagon, or circle). You get one piece of the pattern cut to that shape, with a border, for a logo, an icon or an ornament.
- **Density:** how many stars fit across the shorter side, from 1 (bold) to 12 (fine).

## How fading works

A fade leaves a calm area for text on a post, a card or a cover. The pattern is drawn in full first. Then a soft layer of the background colour is laid over one part of it. The layer is clear where the pattern should show and grows very slowly along a smooth curve until only the background is left, so there is no visible line where the fade begins.

Two spec fields control it. `fade` names the side of the image that fades out. `fade_after` is the percent of the image that shows the pattern. The pattern melts away inside that part and is fully gone at the end of it, and the rest of the image is plain background. So `"fade_after": 40` gives a pattern on 40% of the image and an empty area on the other 60%. It can be 0 to 90, and it is 60 when you do not set it.

| `fade` | The pattern fades out towards | The full pattern stays | Good for |
|---|---|---|---|
| `"top"` | The top edge | At the bottom | A title above the pattern |
| `"bottom"` | The bottom edge | At the top | A greeting or caption under the pattern |
| `"left"` | The left edge | On the right | Text on the left of a wide cover |
| `"right"` | The right edge | On the left | Text on the right of a wide cover |
| `"centre"` | The middle, in a soft circle | Around the edges | Text in the middle, with the pattern as a border |

To decide the direction, think of where your text will go and name that side. To decide the percent, think of how much of the image should stay empty and take it away from 100. For example, `"fade": "right", "fade_after": 40` shows the pattern on the left 40% of the image and leaves the right 60% empty. A larger percent gives more pattern and less empty room.

In a prompt, say it in plain words: "leave room for text at the top", "fade to the right, with 60% of the image empty" or "empty centre for a greeting". In a spec file, set the two fields yourself. Leave `fade` out, or set it to `null`, for no fade.

## Output sizes

| Name | Pixels | Use |
|---|---|---|
| `phone` | 1080 x 2400 | Phone background |
| `desktop` | 3840 x 2160 | Laptop and PC background |
| `story` | 1080 x 1920 | Instagram and Facebook story |
| `instagram_post` | 1080 x 1350 | Instagram portrait post |
| `square_post` | 1080 x 1080 | Square post |
| `facebook_cover` | 1702 x 630 | Facebook page cover |
| `tumblr_header` | 3000 x 1055 | Tumblr header |

## Models

Models are called through OpenRouter. The default is `qwen/qwen4-35b-a3b`, which is cheap and gave 20 valid specs out of 20 test prompts. For photos, `google/gemini-4-hydrogen` read the star count correctly on 20 of 20 test images, the default model on 15 and the free NVIDIA model on 10. Gemini costs about 3.5 cents for each photo. Results are in `eval/results`.

## Critic loop

A second model can look at the drawn image, give it a score from 1 to 10 and suggest a better spec. The loop repeats this up to three times. The code is in `src/vlm/critic.py`, and `eval/critic_eval.py` measures whether the scores really go up and what it costs. With `openai/gpt-6-luna` as the critic, the mean score on 10 prompts went from 5.4 to 7.8. It went up on 8 prompts and down on none, for 2 cents in total. The critic mostly fixes colours that did not match the request.

## Neon backgrounds with ComfyUI (optional)

This step is optional and runs after the engine. It turns a lines-only pattern into a glowing neon background, in the style of futuristic game wallpapers. It uses [ComfyUI](https://www.comfy.org/) and a local image model, so it needs a PC with a GPU. It was tested on a laptop with 6 GB of GPU memory: one 1536 x 864 image takes about 12 seconds.

<img src="docs/gallery/13_neon_lines.png" width="720" alt="Khatam lines in neon colours">

The engine still draws every line. The image model only paints a soft field of colours. ComfyUI blurs that field, gives its colours to the khatam lines, and adds a glow.

```mermaid
flowchart LR
  S[spec with lines_only] --> E[khatam-forge engine] --> P[white lines PNG]
  P --> C[ComfyUI: model paints a soft colour field]
  C --> B[lines take the colours, plus glow]
  P --> B
  B --> O[neon PNG]
```

1. Draw the lines, white on black:

   ```
   .venv\Scripts\python -c "from pathlib import Path; from patterns.spec import PatternSpec; from patterns.render_png import render_png; Path('khatam_lines.png').write_bytes(render_png(PatternSpec.model_validate_json(Path('comfyui/khatam_lines.json').read_text())))"
   ```

2. Copy `khatam_lines.png` into the ComfyUI `input` folder.
3. Open `comfyui/neon_lines.json` in ComfyUI and press Run. Change the seed for a new colour layout, or edit the prompt for other colours.

### Let a critic keep only the calm ones

Some seeds give a loud or harsh image. `comfyui/neon_loop.py` paints one image after another and shows each to a vision model, the theme critic (`src/vlm/theme_critic.py`). The critic scores five checks from 1 to 5: calm mood, clear pattern, no clutter, soft colours, and no faces, text or signatures. An image is kept only when every check is 3 or higher.

```
.venv\Scripts\python comfyui\neon_loop.py --want 2
```

ComfyUI must be open, and the critic needs the OpenRouter key. The script draws the lines PNG, sends it to ComfyUI, and saves the images that pass in `output/`. To use one of the project's named palettes, add `--palette`:

```
.venv\Scripts\python comfyui\neon_loop.py comfyui\stars_8.json --palette meadow --glow "leaf green,cream" --want 2
```

This runs `comfyui/neon_palette.json`. There the image model only decides where the light goes, and the two exact palette colours are painted in by the workflow, so no other colour can appear. Without `--glow` the two brightest colours of the palette are used. `comfyui/stars_8.json` and `comfyui/stars_6.json` are plain 8-point and 6-point star patterns. Bright colours work best: muted earth tones look murky on black.

The same loop can paint a surface in place of neon light. The model paints glazed tiles or wood, and the pattern is laid over it in its own colours (`comfyui/surface.json`):

```
.venv\Scripts\python comfyui\neon_loop.py comfyui\tiles_8.json --surface ceramic --want 2
```

`--surface` takes `ceramic`, `wood` or `sky`. For the sky, use `comfyui/sky_8.json`: its stars are white and soft blue, because the sky shows through the pattern and would turn warm colours like gold into olive. The model sometimes signs its picture in a corner; the critic rejects those images.

Without `--palette`, use `--colours "emerald green and warm beige"` to change the colour words of the prompt (the model follows them only loosely). Use `--url` when ComfyUI listens on another address, and `--tries` to set the most images to paint (8 when you do not set it).

The workflow uses only built-in ComfyUI nodes and these model files: `anima-base-v1.0.safetensors`, `anima-turbo-lora-v0.2.safetensors`, `qwen_3_06b_base.safetensors` and `qwen_image_vae.safetensors`. Anima is under the CircleStone Labs Non-Commercial License: the model is for non-commercial use, and the licence lets you use the images you make for any purpose. Read the [licence](https://huggingface.co/circlestone-labs/Anima/blob/main/LICENSE.md) before you use it.

## Photo credits

The test photos in `eval/photos` come from Wikimedia Commons. Each photo's title, author, licence and source link is listed in `eval/labels.csv`.
