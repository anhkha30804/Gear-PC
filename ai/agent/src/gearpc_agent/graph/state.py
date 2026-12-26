"""What the graph remembers between turns, and what it only needs while answering one."""

from dataclasses import dataclass, field
from typing import Annotated, Any, Literal, NotRequired, TypedDict
from uuid import UUID

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langgraph.channels import UntrackedValue
from pydantic import SecretStr

from gearpc_agent.context.builds import ActiveBuild, BuildCard
from gearpc_agent.context.offers import Offer
from gearpc_agent.context.products import ProductBook
from gearpc_agent.context.prompt import Prompt
from gearpc_agent.context.requirements import Requirements
from gearpc_agent.limits import DEFAULT_LIMITS, Limits
from gearpc_agent.tools.gateway import ToolGateway


class AgentState(TypedDict):
    """Saved in Postgres, so keep it small: chat history belongs in `conversation_turns`."""

    turn_id: str
    # None until the turn is answered. Compare `turn_id` before trusting it: it may belong to an earlier turn.
    answer: str | None
    # The products the answer names, as plain JSON so that a checkpoint can hold them.
    products: list[dict[str, Any]]
    # The builds the answer is about, as plain JSON.
    builds: NotRequired[list[dict[str, Any]]]
    # The cards that wait for a click of the customer, as plain JSON.
    offers: NotRequired[list[dict[str, Any]]]
    # The last cards that were shown, kept while later answers show none.
    shown_offers: NotRequired[list[dict[str, Any]]]
    # The build under discussion, as plain JSON. Written with the answer, like the requirements.
    active_build: NotRequired[dict[str, Any] | None]
    # The ids of the accessories picked together with that build.
    accessories: NotRequired[list[str]]
    # What the customer wants, as plain JSON. Written with the answer, so a failed turn changes nothing.
    requirements: NotRequired[dict[str, Any]]
    # The work on the current turn. Never saved: a crashed turn starts over, and the tools that write
    # recognise work they already did.
    work: Annotated["TurnWork", UntrackedValue]


@dataclass(frozen=True)
class TurnWork:
    """The prompt, then what the model asked and the tools answered; and how much of the limits is used."""

    messages: tuple[BaseMessage, ...] = ()
    products: ProductBook = field(default_factory=ProductBook)
    requirements: Requirements = field(default_factory=Requirements)
    active_build: ActiveBuild | None = None
    # What the last call about builds returned.
    builds: tuple[BuildCard, ...] = ()
    # Picked together with the build under discussion, in this turn or an earlier one.
    accessories: tuple[UUID, ...] = ()
    offers: tuple[Offer, ...] = ()
    # From earlier turns.
    shown_offers: tuple[Offer, ...] = ()
    # Products the code looked up itself to verify an answer. The LLM never sees them.
    looked_up: tuple[dict[str, Any], ...] = ()
    # The answer that was sent back, once, because it stated something without evidence.
    sent_back: str | None = None
    # The answer the customer gets, when it is not what the model wrote last.
    verified_answer: str | None = None
    tool_rounds: int = 0
    failed_rounds: int = 0
    tool_tokens: int = 0


@dataclass(frozen=True)
class TurnContext:
    """Input for one run; never saved. It can be rebuilt from the database after a crash."""

    model: BaseChatModel
    tools: ToolGateway
    prompt: Prompt
    # Lets the backend tell whose builds they are.
    access_token: SecretStr
    # "log" only reports what an answer states without evidence.
    evidence_mode: Literal["log", "enforce"] = "enforce"
    limits: Limits = DEFAULT_LIMITS


def new_turn(turn_id: str) -> AgentState:
    """The graph's input. It clears what the previous turn left behind, except the requirements,
    the build under discussion and the cards shown last."""
    return {
        "turn_id": turn_id,
        "answer": None,
        "products": [],
        "builds": [],
        "offers": [],
        "work": TurnWork(),
    }
