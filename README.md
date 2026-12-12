# khatam-forge

Islamic geometric pattern generator. A VLM chooses the design as a JSON spec, Python draws clean SVG.

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
python -m patterns.render_svg examples   # renders every examples/*.json to SVG
pytest
```
