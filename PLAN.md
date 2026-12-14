# khatam-forge: Islamic pattern generator with a VLM

Project plan, 2026-12-12.

## Goal

A small Python project that draws Islamic geometric ornaments as clean SVG. A vision language model (VLM) on OpenRouter helps choose the design: it reads a photo of a real tile, writes a design from a text prompt, or critiques a drawing. Python always does the drawing.

It joins craft (Islamic ornament drawing) with engineering (LLM structured output, evaluation, cost control).

## Main idea: the model chooses, Python draws

Models are weak at exact geometry. So the model never writes SVG. It writes a small JSON spec. Python checks the spec and draws it.

```mermaid
flowchart LR
  A[Text prompt] --> M[VLM on OpenRouter]
  B[Tile photo] --> M
  M --> S[JSON spec]
  S --> V[Validate with pydantic]
  V --> G[Geometry engine]
  G --> SVG[SVG output]
  SVG --> P[PNG render]
  P --> C[VLM critic]
  C -->|spec changes| S
```

Example spec:

```json
{
  "tiling": "square",
  "star": {"points": 8, "inner_ratio": 0.62},
  "line": {"width": 1.6, "interlace": false},
  "palette": ["#1f3a3d", "#c2a46b", "#b5735a"],
  "canvas": {"width": 1280, "height": 320}
}
```

## Phases

Each phase is small and ends with something you can show.

1. **Geometry engine, no AI.** Spec to SVG for 8-point stars on a square grid, and 6 and 12-point stars on a hexagonal grid. Done when 5 example specs render and the spec checks have unit tests.
2. **Text to pattern.** The model writes a spec from a sentence like "calm 10-point star, muted blues". Retry once if the spec is not valid. Done when you can report the valid-spec rate on 20 prompts.
3. **Photo to pattern.** The VLM reads a tile photo and writes a spec. Done when 3 models are compared on 10 to 20 labelled photos, with accuracy and cost.
4. **Critic loop.** Render to PNG, ask a VLM to score it and suggest spec changes, up to 3 rounds. Done when you can show whether scores really go up, and what it costs.
5. **Polish.** README with a gallery, a short demo, and a Medium article about the evaluation.

## Status (2026-12-13)

- Phase 1, geometry engine: done.
- Phase 2, text to pattern: done. 20/20 valid specs with qwen/qwen4-35b-a3b. Also added: traditional and modern named palettes, output size presets, PNG export, a density setting.
- Phase 3, photo to pattern: done. On 20 labelled images, Gemini read 20/20 star counts, Qwen 15/20, the free NVIDIA model 10/20. Gemini cost about $0.69 for the run; the others cost under one cent.
- Detail roadmap (below): steps 1 to 9 done.
- Phase 4, critic loop: code and tests done (`src/vlm/critic.py`, `eval/critic_eval.py`). On 10 prompts with openai/gpt-6-luna as the critic, the mean score went from 5.4 to 7.8. It went up on 8 prompts and down on none, and the whole run cost $0.02. By eye, 7 of the 10 final images follow the prompt clearly better, mostly in colour. The first critic choice, openai/gpt-6.2-sol, was dropped as too costly.
- Phase 5, polish: README and a short demo first. The Medium article is on hold.

## Next steps

After phase 5:

- **Persian girih.** True 10-fold patterns built from decagons, pentagons and bow ties, in place of the simple rhombic grid used for 10-point stars now.
- **Tidy-ups from the code review:**
  - Move pytest to a dev-only dependency group.
  - Add a test that woven straps really go over, then under, then over.
  - Document which option wins when both `metallic` and `one_colour` are set (metallic does).

## Detail roadmap

Goal: move from simple stars towards the richness of real tilework: many small interlocking shapes, several colours, woven straps. Each step ends with before and after images.

1. **A colour for each kind of shape.** Petals, centre stars and alternating stars each take their own colour from a palette of up to six.
2. **Polygons in contact (Hankin's method).** Lines grow from the middle of each edge of a base tiling until they meet. One method gives most classic patterns, and opens 10 and 16-point stars and line lattices.
3. **True woven straps.** Lines become wide bands that pass over and under each other.
4. **Finer rosette detail.** Smaller stars and shapes nested inside the large ones.
5. **One-colour option.** Every part of the pattern is a shade of one chosen colour, lighter or darker, with different levels of transparency. It reuses the per-shape colours of step 1.
6. **Metallic effect.** Woven straps drawn as polished metal rods with highlights and soft shadows, in shades of one colour on a pale background. Dark backgrounds and glowing light points were tried and dropped after review.
7. **Glazed tile effect.** Every piece is a little lighter or darker than its neighbours, under a wavy shine, like hand-made zellige.
8. **Carved relief effect.** The lines stand up from the surface, with light from the upper left and a soft shadow.
9. **Fade.** The pattern fades into the background at the top, the bottom, the left, the right or the centre, to leave room for text on posts. `fade_after` sets the percent of the image that shows the pattern; the rest is plain background.
10. **Single unit in a frame.** One piece of the pattern cut to a hexagon, octagon or circle, with a border, for logos, icons and ornaments. A lines-only style is done (`lines_only`, 2026-12-15). Still to do for units: the star-and-hexagon lattice from Hadeel's reference image.

11. **Curved petals (arcs with lines).** Moroccan work often mixes compass arcs with straight lines. With `arcs` on, two circular arcs run from each star's centre to each of its points and make a curved petal, so every star holds a flower that crosses its straight lines.
12. **Lantern tiles.** The pattern is cut into Moroccan lantern tiles, from Hadeel's sample image. The outline of a tile is made of arcs joined by short straight lines. Every tile has its own tone, and a wide pale joint runs between them.
13. **Stone net.** The lantern net drawn as raised straps of carved stone over the tile work, after the wall of the Hassan II Mosque in Hadeel's second sample. Still to do: stepped arches that weave, and a flower shape in each opening. A first try at the flower (eight thin curved petals, 2026-12-14) was dropped as not artistic enough; a new try needs a richer, hand-drawn-looking motif.

## Plant patterns (islimi): planned steps

From the research note of 2026-12-13 on plant patterns. The engine draws stars; stems, leaves and flowers are new ground, so the steps go from small to large. Each one needs Hadeel's go-ahead.

```mermaid
flowchart LR
  B[A. Weaving arches, sebka] --> C[B. Flower sprays in a frame]
  C --> D[C. Rumi rosette]
  D --> E[D. Stems and flowers on a tile]
```

| Step | What | Size | Risk |
|---|---|---|---|
| A | **Weaving arches (sebka).** The stone net as stepped arches that pass over and under each other. The weave works on straight lines today, so it must learn arcs. | Medium | Medium |
| B | **Flower sprays in a frame.** One small plant on each spoke around a centre rosette, with no shared stem, after bidri metalwork. Needs a first motif set (rosette, bud, leaf) and a spec that has no star. | Medium to large | Medium: drawn flowers can look clumsy |
| C | **Rumi rosette.** One loop of arcs in a wedge, turned 8 or 12 times, drawn as woven bands with split-leaf ends. Builds on step A. | Large | High |
| D | **Stems and flowers on a tile.** A square tile that repeats, with spiral stems and four or five flower kinds, as on Persian carpets. A new growth engine, so it gets its own plan first. | Very large | High |

Not planned: free scrolls with no symmetry (Ottoman saz style).

Test images for these steps: drawn by the engine first, where the answer is known. Real images only from CC0 or public-domain sources (The Met and Cleveland open access, Owen Jones plates), kept as a CSV of links with credits. Not for the repo: JONES-19 (CC BY-NC-ND), the Kaggle Qajar carpet set (museum and private photos), stock images. No new library for weaving; the SİMETRİ package has no clear licence.

Out of scope: 3D carved vaults (muqarnas).

## Models to compare

Prices from OpenRouter's model list on 2026-12-12, per million tokens (input / output). Quality is not known yet; phase 3 tests it.

| Role | Model | Price |
|---|---|---|
| Building and text to pattern | qwen/qwen4-35b-a3b | $0.02 / $0.14 |
| Free option | nvidia/nemotron-3.5-super-vl:free | free |
| Reading photos | google/gemini-4-hydrogen | $1.50 / $7.50 |
| Critic | openai/gpt-6-luna | $0.10 / $0.50 |

Use a different model as the critic than the one that made the spec, so it does not just approve its own work.

## Evaluation

- **Photo to pattern:** label each photo (star points, symmetry, tiling). Score exact matches per field.
- **Text to pattern:** valid-spec rate, and whether the spec follows the prompt.
- **Critic loop:** score per round, plus own judgment on 10 before-and-after pairs.
- **Cost and speed:** cost and time per call for each model.

## Repo layout

```
khatam-forge/
  src/patterns/   spec.py, geometry.py, render_svg.py, render_png.py
  src/vlm/        client.py (OpenRouter), text_to_spec.py, photo_to_spec.py, critic.py, prompts/
  eval/           photos/, labels.csv, run_eval.py, results/
  examples/       specs and SVG gallery
  tests/
```

The OpenRouter API works with the OpenAI Python SDK by changing the base URL, so the client stays small.

## Risks

- **Photo rights:** use own photos, or openly licensed ones with credit.
- **Models miscount star points:** keep the spec small, and check it before drawing.
- **API key:** keep it in an environment variable, never in the repo.
- **Cost:** set a spending limit on the OpenRouter key.

## Decisions

- **Start simple:** 8-point star (khatam) on a square grid, then 6 and 12-point stars on a hexagonal grid. Persian girih (10-fold, with pentagon shapes) comes after phase 4.
- **Test photos:** openly licensed photos from Wikimedia Commons, with credit in the repo, plus synthetic test images drawn by the engine, where the right answer is known exactly.
- **Repo name:** khatam-forge. Khatam is the 8-point star the project starts with.
