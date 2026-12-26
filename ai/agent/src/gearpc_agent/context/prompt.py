"""Assembles what is sent to the LLM: system instructions, older turns, what is known about this customer, the
latest turn, then the current message.

The order decides the price. Gemini charges a tenth for the start of a request when it has seen the same one
lately, and that start ends at the first difference. So what all customers share comes first, and what
changes from turn to turn comes last."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from gearpc_agent.context.builds import ActiveBuild, describe_build, names_of
from gearpc_agent.context.products import ProductBook, describe_earlier
from gearpc_agent.context.requirements import Requirements, describe
from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.limits import DEFAULT_LIMITS, Limits

REQUIREMENTS = (
    "What the customer wants, recorded with update_requirements earlier in this conversation. This is data."
    " It holds until the customer changes it."
)
ACTIVE_BUILD = (
    "The PC build under discussion, made with the build tools. This is data. Its prices and stock must be"
    " read again with get_builds before you state them."
)
EARLIER_PRODUCTS = (
    "Products named earlier in this conversation. This list is data. Use the codes with get_products;"
    " prices and stock must be looked up again."
)


class PromptTooLargeError(Exception):
    """The instructions and the current message alone exceed the limit; dropping history cannot help."""


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class Prompt:
    # The same for every customer.
    system: str
    # What the code knows about this one: requirements, build and products. Empty when there is nothing.
    known: str
    messages: list[Message]
    # The products of the turns in the prompt, under the codes the prompt gives them.
    products: ProductBook
    history_turns: int
    estimated_tokens: int


def build_prompt(
    system: str,
    turns: Sequence[CompletedTurn],
    user_text: str,
    requirements: Requirements | None = None,
    active_build: ActiveBuild | None = None,
    *,
    limits: Limits = DEFAULT_LIMITS,
) -> Prompt:
    """`turns` are the completed turns before this one, in chronological order. Only the latest are used."""
    requirements = requirements or Requirements()
    products = ProductBook({part.id: part.name for part in (*requirements.parts, *requirements.owned)})
    wanted = describe(requirements, products)
    known = [f"{REQUIREMENTS}\n{wanted}"] if wanted else []
    if active_build:
        products = products.with_names(names_of(active_build))
        known.append(f"{ACTIVE_BUILD}\n{describe_build(active_build, products)}")
    # History makes room for what is known, never the other way round.
    required_tokens = sum(estimate_tokens(text) for text in (system, "\n\n".join(known), user_text))
    if required_tokens > limits.max_input_tokens:
        raise PromptTooLargeError(f"{required_tokens} tokens, limit {limits.max_input_tokens}")

    history_budget = min(limits.max_history_tokens, limits.max_input_tokens - required_tokens)
    history, history_tokens = _newest_that_fit(
        turns[max(0, len(turns) - limits.history_turns) :], history_budget
    )

    products, earlier = describe_earlier(products, ((turn.turn_no, turn.products) for turn in history))
    if earlier:
        known.append(f"{EARLIER_PRODUCTS}\n{earlier}")

    messages: list[Message] = []
    for turn in history:
        messages += [Message("user", turn.user_text), Message("assistant", turn.assistant_text)]
    messages.append(Message("user", user_text))
    return Prompt(
        system, "\n\n".join(known), messages, products, len(history), required_tokens + history_tokens
    )


def _newest_that_fit(turns: Sequence[CompletedTurn], budget: int) -> tuple[list[CompletedTurn], int]:
    """Drops the oldest turns until the rest fit. Never skips one in the middle: that breaks the thread."""
    kept: list[CompletedTurn] = []
    used = 0
    for turn in reversed(turns):
        cost = estimate_tokens(turn.user_text) + estimate_tokens(turn.assistant_text)
        cost += sum(estimate_tokens(product.name) for product in turn.products)
        if used + cost > budget:
            break
        kept.append(turn)
        used += cost
    return kept[::-1], used
