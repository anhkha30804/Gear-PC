"""Assembles what is sent to the LLM: system instructions, recent turns, then the current message."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.context.window import CompletedTurn, select_history

# Starting values from the design document, section 9; tune them with measurements from real conversations.
MAX_INPUT_TOKENS = 16_000
MAX_HISTORY_TOKENS = 5_000


class PromptTooLargeError(Exception):
    """The instructions and the current message alone exceed the limit; dropping history cannot help."""


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class Prompt:
    system: str
    messages: list[Message]
    history_turns: int
    estimated_tokens: int


def build_prompt(system: str, turns: Sequence[CompletedTurn], user_text: str) -> Prompt:
    """`turns` are the completed turns before this one, in chronological order."""
    required_tokens = estimate_tokens(system) + estimate_tokens(user_text)
    if required_tokens > MAX_INPUT_TOKENS:
        raise PromptTooLargeError(f"{required_tokens} tokens, limit {MAX_INPUT_TOKENS}")

    history_budget = min(MAX_HISTORY_TOKENS, MAX_INPUT_TOKENS - required_tokens)
    history, history_tokens = _newest_that_fit(select_history(turns), history_budget)

    messages: list[Message] = []
    for turn in history:
        messages += [Message("user", turn.user_text), Message("assistant", turn.assistant_text)]
    messages.append(Message("user", user_text))
    return Prompt(system, messages, len(history), required_tokens + history_tokens)


def _newest_that_fit(turns: list[CompletedTurn], budget: int) -> tuple[list[CompletedTurn], int]:
    """Drops the oldest turns until the rest fit. Never skips one in the middle: that breaks the thread."""
    kept: list[CompletedTurn] = []
    used = 0
    for turn in reversed(turns):
        cost = estimate_tokens(turn.user_text) + estimate_tokens(turn.assistant_text)
        if used + cost > budget:
            break
        kept.append(turn)
        used += cost
    return kept[::-1], used
