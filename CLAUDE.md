# khatam-forge

Islamic geometric pattern generator. A VLM writes a small JSON spec; Python validates it and draws SVG. The model never writes SVG. See docs/ARCHITECTURE.md.

## Commands

- Install: `.venv\Scripts\python -m pip install -e .`
- Render examples: `.venv\Scripts\python -m patterns.render_svg examples`
- Prompt to SVG and PNG in every output size: `.venv\Scripts\python -m vlm.text_to_spec "calm khatam in turquoise and gold"`
- Text-to-pattern eval (needs the key in `.env`): `.venv\Scripts\python eval\run_eval.py`
- Photo-to-pattern eval (about $0.70 with the default three models; pass model names to run fewer): `.venv\Scripts\python eval\photo_eval.py`
- Critic-loop eval (paid critic model, under $1; ask first): `.venv\Scripts\python eval\critic_eval.py`
- Test: `.venv\Scripts\python -m pytest`

## Rules

- Keep code small, clean and readable.
- Ask before adding a file or dependency that was not asked for.
- Do not push or add a git remote unless asked.
- Keep API keys in environment variables or `.env` (ignored), never in the repo.
