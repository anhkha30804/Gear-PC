"""A past turn, as the LLM sees it. Older ones stay in the database, just not in the prompt."""

from pydantic import Field
from pydantic.dataclasses import dataclass

from gearpc_agent.context.products import ProductCard


@dataclass(frozen=True)
class CompletedTurn:
    turn_no: int
    user_text: str
    assistant_text: str
    # The products the answer named, in that order.
    products: list[ProductCard] = Field(default_factory=list)
