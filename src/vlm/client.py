"""OpenRouter client: the OpenAI SDK pointed at OpenRouter's URL.

The key is read from the OPENROUTER_API_KEY environment variable or a local .env file.
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

DEFAULT_MODEL = "qwen/qwen4-35b-a3b"
FREE_MODEL = "nvidia/nemotron-3.5-super-vl:free"


def complete(system: str, messages: list[dict], model: str = DEFAULT_MODEL) -> str:
    """Send a chat to the model and return the text of its reply."""
    load_dotenv()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("Set OPENROUTER_API_KEY in the environment or in .env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
    response = client.chat.completions.create(
        model=model,
        temperature=0,  # same prompt, same spec
        messages=[{"role": "system", "content": system}, *messages],
    )
    # OpenRouter can answer with an error and no choices; an empty reply lets the caller retry.
    return response.choices[0].message.content or "" if response.choices else ""
