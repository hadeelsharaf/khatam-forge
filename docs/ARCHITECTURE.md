# Architecture

The model chooses, Python draws. A model (later phases) or a person writes a small JSON spec. Python checks it and turns it into SVG. The model never writes SVG.

```mermaid
flowchart LR
  T[text prompt] --> M[vlm: model on OpenRouter]
  M -->|retry once if invalid| J[spec JSON] --> S[spec.py: validate]
  S --> G[geometry.py: star polygons on a grid]
  G --> R[render_svg.py: SVG text]
  R --> F[examples/*.svg]
```

## Modules

- **`patterns/spec.py`**: pydantic models for the spec. Rejects unknown fields and bad values. Rule: 8-point stars use the square grid; 6 and 12-point stars use the hex grid.
- **`patterns/geometry.py`**: pure maths. Places star polygons on a square or hex grid. The outer radius is half the grid spacing, so stars touch at their points. Grid spacing is half the shorter side of the canvas.
- **`patterns/render_svg.py`**: standard library only. Palette order is background, line, star fill. `interlace: true` draws a thin background line inside a thick one. `python -m patterns.render_svg examples` renders every spec in a folder.
- **`vlm/client.py`**: the OpenAI SDK pointed at OpenRouter. Reads `OPENROUTER_API_KEY` from the environment or `.env`.
- **`vlm/text_to_spec.py`**: sends the prompt with the spec's JSON schema, checks the reply with `PatternSpec`, and on an invalid reply sends the error back once.
- **`eval/run_eval.py`**: runs 20 prompts, prints the valid-spec rate, and writes a gallery to `eval/results/text_to_spec.html`.

Each module depends only on the one before it, so each part can be tested alone.
