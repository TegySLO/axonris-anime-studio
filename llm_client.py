# llm_client.py -- the only place this package talks to an LLM. Standalone on
# purpose: the original version of this tool (inside the Axonris Main Engine
# repo) calls Axonris_AI_Framework/scripts/bot_utils.py, which Gabrijel does
# not have. This file needs nothing but `pip install openai` and your own
# API key -- works with OpenAI itself, or any OpenAI-compatible endpoint
# (set OPENAI_BASE_URL to point it elsewhere).
import os
import re

from openai import OpenAI

DEFAULT_MODEL = "gpt-4.1"


def _load_dotenv() -> None:
    """Reads KEY=VALUE lines from a .env file in the current directory into
    os.environ, without overwriting a variable the shell already set. No
    extra dependency (python-dotenv) needed for this one simple format."""
    path = os.path.join(os.getcwd(), ".env")
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            if key and key not in os.environ:
                os.environ[key] = value.strip()


_load_dotenv()

_FENCED_BLOCK_RE = re.compile(r"```(?:json)?\s*\n(.*?)\n?```", re.DOTALL)


class MissingApiKeyError(RuntimeError):
    pass


def get_client() -> OpenAI:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise MissingApiKeyError(
            "OPENAI_API_KEY is not set. Put your key in a .env file or "
            "export it in your shell before running this tool.")
    base_url = os.environ.get("OPENAI_BASE_URL") or None
    return OpenAI(api_key=api_key, base_url=base_url)


def get_model() -> str:
    return os.environ.get("OPENAI_MODEL", DEFAULT_MODEL)


def complete(messages: list[dict]) -> str:
    client = get_client()
    response = client.chat.completions.create(model=get_model(), messages=messages)
    return response.choices[0].message.content or ""


def clean_json_content(raw: str) -> str:
    """Pulls the JSON out of a markdown code fence (```json ... ``` or
    ``` ... ```) some models wrap their answer in, even with leading prose
    before it; otherwise just strips surrounding whitespace."""
    match = _FENCED_BLOCK_RE.search(raw)
    return (match.group(1) if match else raw).strip()
