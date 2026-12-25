"""Chooses which past turns the LLM sees. Older ones stay in the database, just not in the prompt."""

from collections.abc import Sequence
from dataclasses import dataclass

# Includes the turn being answered, so at most 9 completed turns go with it.
MAX_CONTEXT_TURNS = 10
MAX_HISTORY_TURNS = MAX_CONTEXT_TURNS - 1


@dataclass(frozen=True)
class CompletedTurn:
    turn_no: int
    user_text: str
    assistant_text: str


def select_history(turns: Sequence[CompletedTurn]) -> list[CompletedTurn]:
    """The latest completed turns. `turns` is in chronological order, and so is the result."""
    return list(turns[-MAX_HISTORY_TURNS:])
