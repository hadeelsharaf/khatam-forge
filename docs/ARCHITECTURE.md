# Architecture

The model chooses, Python draws. A model (later phases) or a person writes a small JSON spec. Python checks it and turns it into SVG. The model never writes SVG.

```mermaid
flowchart LR
  T[text prompt] --> M[vlm: model on OpenRouter]
  P[tile photo] --> M
  M -->|retry once if invalid| J[spec JSON] --> S[spec.py: validate]
  S --> G[geometry.py: star polygons on a grid]
  G --> R[render_svg.py: SVG text]
  R --> F[examples/*.svg]
  R --> C[critic.py: second model scores the image]
  C -->|better spec, up to 3 rounds| S
```

## Modules

- **`patterns/spec.py`**: pydantic models for the spec. Rejects unknown fields and bad values. Rule: 8-point stars use the square grid; 6 and 12-point stars use the hex grid.
- **`patterns/geometry.py`**: pure maths. Places star polygons on a square or hex grid. The outer radius is half the grid spacing, so stars touch at their points. On the square grid a small star fills each gap between four stars, so the gaps do not read as crosses. Each star also gets a smaller centre star, turned to meet its inner corners, so it reads as a rosette with petals. A second, smaller star nested inside the centre star gives the rosette a core. Grid spacing is the shorter side of the canvas divided by `density` (default 2). Gaps between stars are filled with Hankin's polygons-in-contact method: every star point that touches no neighbour sends its two lines on into the gap until they meet lines from other stars (`geometry.gaps`). On the rhombic grid the gaps are lopsided, so each one gets a plain triangle between its three star points instead. Grids: `square` (8 or 16-point stars), `hex` (6 or 12), `rhombic` (10).
- **`patterns/render_svg.py`**: standard library only. Palette order is background, line, petals, centre stars, then extra petal colours that neighbouring stars take in turn. With `metallic: true` everything is drawn in the third palette colour: lines take a metal gradient (dark shade, pale tint, near white) that repeats across the canvas, the backdrop is a pale radial gradient, and fills are solid tints under a light glaze. Woven straps get a soft shadow underneath and a bright middle line, so they look like rounded metal rods. `effect` adds a finish with SVG filters: `glazed` gives each piece its own tone (a seeded random light or dark overlay) under a wavy shine made from noise and lighting; `relief` lights the lines from the upper left and adds a soft shadow. `fade` covers the top, bottom, left, right or centre with a gradient of the background colour; the pattern is gone after `fade_after` percent of the image, and the cover grows along a smooth curve before that point. `frame` draws one unit: the star nearest the middle is moved to the middle, the pattern is scaled so the frame's sides pass through the centres of a ring of stars, and everything is clipped to a hexagon, octagon or circle with a border in the line colour. `arcs: true` adds curved petals: `geometry.curved_petals` gives the tips of a star and the radius at which two circular arcs from the centre to each tip make petals that just touch their neighbours, and the renderer draws them a little lighter than the star, with the same line. `lantern` lays Moroccan lantern shapes over the pattern, as flat `"tiles"` or as a raised `"stone"` net (three strokes: a darker edge, the stone and a line of light, under a soft shadow filter): `geometry.lanterns` gives each tile's outline (round tiles in rows, every second row moved half a step, with a spike up and down that fills the space between the tiles of the next row), and the renderer draws each tile as a path of arcs and short lines, with a white tint in one of three strengths and a wide joint in the background colour. With `lines_only: true` every fill takes the background colour, so only the lines show. With `one_colour: true` the palette is replaced by shades of its third colour: a pale background, a solid line and fills at different levels of transparency. `interlace: true` draws the lines as wide straps that pass over and under each other: `geometry.weave` finds every point where four lines meet and returns the short piece of strap to draw on top there. `python -m patterns.render_svg examples` renders every spec in a folder.
- **`patterns/render_png.py`**: turns the SVG into a PNG at the canvas size, using `resvg-py`.
- **`vlm/client.py`**: the OpenAI SDK pointed at OpenRouter. Reads `OPENROUTER_API_KEY` from the environment or `.env`.
- **`vlm/text_to_spec.py`**: sends the prompt with the spec's JSON schema, checks the reply with `PatternSpec`, and on an invalid reply sends the error back once.
- **`vlm/photo_to_spec.py`**: sends a tile photo to the model with the same rules and the same retry, and gets a spec back.
- **`vlm/critic.py`**: draws the spec as a small PNG and sends it, with the request and the spec, to a second model. That model gives a score from 1 to 10 and a better spec. The loop repeats up to three times and stops early when the critic keeps the spec or its reply cannot be used. The canvas is never changed.
- **`vlm/theme_critic.py`**: judges a finished image, not a spec. A model scores five checks from 1 to 5 (calm mood, clear pattern, no clutter, soft colours, no faces or text), and the image passes when every check is 3 or higher. Used by `comfyui/neon_loop.py`, an optional script outside the package: it sends `comfyui/neon_lines.json` to a running ComfyUI with one seed after another and keeps the images that pass.
- **`eval/run_eval.py`**: runs 20 prompts, prints the valid-spec rate, and writes a gallery to `eval/results/text_to_spec.html`.
- **`eval/critic_eval.py`**: runs the critic loop on 10 prompts, prints the score per round and the cost, and writes `eval/results/critic_loop.html`.
- **`eval/photo_eval.py`**: runs several models on the labelled images in `eval/photos` (labels and photo credits in `eval/labels.csv`), prints points accuracy, cost and time per model, and writes `eval/results/photo_to_spec.html`.

Each module depends only on the one before it, so each part can be tested alone.

## Output sizes

`SIZES` in `patterns/spec.py` names the sizes; `spec.resized(name)` puts a design on one. SVG is a vector format, so the numbers set the shape of the image, and it stays sharp at any scale.

| Name | Pixels | Source |
|---|---|---|
| `phone` | 1080 x 2400 | common 20:9 phone screen (no official standard) |
| `desktop` | 3840 x 2160 | 16:9, 4K (no official standard) |
| `story` | 1080 x 1920 | 9:16, Instagram and Facebook stories ([Instagram help](https://help.instagram.com/1038071743007909)) |
| `instagram_post` | 1080 x 1350 | 4:5; Instagram accepts 1.91:1 to 3:4 at 1080 wide ([Instagram help](https://help.instagram.com/1631821640426723/)) |
| `square_post` | 1080 x 1080 | 1:1, works on Instagram, Facebook and Tumblr |
| `facebook_cover` | 1702 x 630 | twice the official 851 x 315 ([Facebook help](https://www.facebook.com/help/125379114252045)) |
| `tumblr_header` | 3000 x 1055 | Tumblr's default header size (community source, not Tumblr help) |
