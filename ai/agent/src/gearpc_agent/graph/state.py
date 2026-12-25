"""What the graph remembers between turns, and what it is only handed for one turn."""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel

from gearpc_agent.context.prompt import Prompt


class AgentState(TypedDict):
    """Saved in Postgres after every step, so keep it small: chat history belongs in `conversation_turns`."""

    turn_id: str
    # None until the turn is answered. Compare `turn_id` before trusting it: it may belong to an earlier turn.
    answer: str | None


@dataclass(frozen=True)
class TurnContext:
    """Input for one run; never saved. It can be rebuilt from the database after a crash."""

    model: BaseChatModel
    prompt: Prompt
