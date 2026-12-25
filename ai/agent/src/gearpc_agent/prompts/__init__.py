"""Instructions given to the LLM, kept as Markdown so they can be edited without touching code."""

from functools import cache
from importlib.resources import files


@cache
def system_prompt() -> str:
    return files(__name__).joinpath("system.md").read_text(encoding="utf-8").strip()
