"""Critic-loop eval: do the critic's scores go up over the rounds, and what does it cost?

Usage: python eval/critic_eval.py [critic model]
Writes eval/results/critic_loop.html and prints the mean score per round and the cost.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from html import escape
from pathlib import Path

from dotenv import load_dotenv
from photo_eval import spent
from run_eval import PROMPTS

from patterns.render_svg import render_svg
from vlm.client import complete
from vlm.critic import refine
from vlm.text_to_spec import text_to_spec

CRITIC = "openai/gpt-6.2-sol"

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>khatam-forge: critic loop</title>
<style>
  body {{ font-family: system-ui, sans-serif; color: #2b2b3a; background: #fff; margin: 2rem; }}
  h1 {{ border-left: 12px solid #C8A8E9; padding-left: .6rem; }}
  h2 {{ font-size: 1rem; border-top: 8px solid #A7D3F0; padding-top: .6rem; margin-top: 2rem; }}
  .row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }}
  figure {{ margin: 0; padding: .6rem; border: 1px solid #B8D8F5; border-radius: 8px; }}
  svg {{ width: 100%; height: auto; max-height: 260px; }}
  figcaption {{ font-size: .85rem; margin-top: .4rem; }}
</style>
<h1>Critic loop</h1>
<p>Critic: {critic}. Mean score at the start: {start:.1f}. Mean score at the end: {end:.1f}.
Prompts where the score went up: {up}/{total}; went down: {down}/{total}. Cost: ${cost:.2f}.</p>
{rows}
"""


def run(prompt: str, critic: str):
    spec, _ = text_to_spec(prompt, complete)
    return prompt, refine(prompt, spec, partial(complete, model=critic)) if spec else []


def main(critic: str = CRITIC) -> None:
    load_dotenv()
    before = spent()
    with ThreadPoolExecutor(5) as pool:
        results = [r for r in pool.map(partial(run, critic=critic), PROMPTS[:10]) if r[1]]
    time.sleep(5)  # give OpenRouter a moment to add up the cost
    cost = spent() - before

    rows = []
    for prompt, history in results:
        figures = "".join(
            f"<figure>{render_svg(spec)}<figcaption><b>Round {i}: {score}/10</b><br>{escape(reason)}</figcaption></figure>"
            for i, (spec, score, reason) in enumerate(history)
        )
        rows.append(f'<h2>{escape(prompt)}</h2>\n<div class="row">{figures}</div>')
        print(f"{' -> '.join(str(score) for _, score, _ in history):<20} {prompt}")
    first = [history[0][1] for _, history in results]
    last = [history[-1][1] for _, history in results]
    total = len(results)
    summary = dict(
        start=sum(first) / total, end=sum(last) / total, total=total, cost=cost,
        up=sum(b > a for a, b in zip(first, last)), down=sum(b < a for a, b in zip(first, last)),
    )
    out = Path(__file__).parent / "results" / "critic_loop.html"
    out.write_text(PAGE.format(critic=escape(critic), rows="\n".join(rows), **summary), encoding="utf-8")
    print("mean score {start:.1f} -> {end:.1f}; up {up}/{total}, down {down}/{total}; cost ${cost:.2f}".format(**summary))
    print(f"wrote {out}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
