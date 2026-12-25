"""PC builds: the one under discussion, what the customer sees as a card, and what the LLM reads."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from gearpc_agent.context.products import ProductBook


class BuildPart(BaseModel):
    model_config = ConfigDict(frozen=True)

    part_type: str
    # None for a part the customer owns that the shop does not sell.
    product_id: UUID | None
    variant_id: UUID | None
    name: str
    quantity: int
    # VND. 0 for a part the customer owns.
    unit_price: int
    owned: bool
    available: bool


class BuildCard(BaseModel):
    """One version of a build as the backend returned it; never what the LLM wrote."""

    model_config = ConfigDict(frozen=True)

    build_id: UUID
    version_id: UUID
    version: int
    # Why it is proposed, such as "recommended". None for a version the customer changed.
    kind: str | None
    budget: int
    total_price: int
    # None: a part is no longer sold.
    current_total_price: int | None
    over_budget_by: int | None
    available: bool
    verdict: str
    score: float | None
    parts: list[BuildPart]
    checks: list[str]


class ActivePart(BaseModel):
    part_type: str
    id: UUID | None
    name: str
    quantity: int


class ActiveBuild(BaseModel):
    """The version under discussion, saved in the graph state. No price: it is read again when it matters."""

    build_id: UUID
    version: int
    parts: list[ActivePart]


def activate(card: BuildCard) -> ActiveBuild:
    return ActiveBuild(
        build_id=card.build_id,
        version=card.version,
        parts=[
            ActivePart(part_type=part.part_type, id=part.product_id, name=part.name, quantity=part.quantity)
            for part in card.parts
        ],
    )


def names_of(build: ActiveBuild) -> dict[UUID, str]:
    return {part.id: part.name for part in build.parts if part.id}


def describe_build(build: ActiveBuild, products: ProductBook) -> str:
    """For the LLM. The parts must be in `products`."""
    lines = [f"Version {build.version}:"]
    for part in build.parts:
        code = products.code_of(part.id) if part.id else "owned"
        times = f" x{part.quantity}" if part.quantity > 1 else ""
        lines.append(f"{part.part_type}: {code} = {part.name}{times}")
    return "\n".join(lines)


def for_model(
    data: dict[str, Any], cards: Sequence[BuildCard], products: ProductBook
) -> tuple[ProductBook, dict[str, Any]]:
    """A tool result for the LLM. The first build is shown in full, the others by how they differ from it:
    that is what the customer should hear, and the LLM neither compares nor subtracts reliably."""
    names = {part.product_id: part.name for card in cards for part in card.parts if part.product_id}
    products = products.with_names(names)
    builds = [_shown(card, card.parts, products) for card in cards[:1]]
    for card in cards[1:]:
        first = cards[0]
        same = {(part.part_type, part.name, part.quantity) for part in first.parts}
        different = [part for part in card.parts if (part.part_type, part.name, part.quantity) not in same]
        kinds = {part.part_type for part in card.parts}
        builds.append(
            {
                **_shown(card, different, products, key=f"parts_unlike_version_{first.version}"),
                "price_compared": _difference(card.total_price - first.total_price, first.version),
                "without": [part.part_type for part in first.parts if part.part_type not in kinds],
            }
        )
    return products, {**data, "builds": builds}


def _shown(
    card: BuildCard, parts: Sequence[BuildPart], products: ProductBook, key: str = "parts"
) -> dict[str, Any]:
    changed = card.current_total_price != card.total_price
    return {
        # A label of its own: with only the number, the LLM called a later version "bộ 1" again.
        "called": f"bộ {card.version}",
        "version": card.version,
        "kind": card.kind,
        "total_price": card.total_price,
        "total_price_today": (card.current_total_price or "a part is no longer sold") if changed else None,
        "over_budget_by": card.over_budget_by,
        "cannot_be_bought_now": [part.name for part in card.parts if not part.available],
        "verdict": card.verdict,
        "checks": card.checks,
        key: [
            {
                "part_type": part.part_type,
                "code": products.code_of(part.product_id) if part.product_id else None,
                "name": part.name,
                "quantity": part.quantity if part.quantity > 1 else None,
                "unit_price": "owned" if part.owned else part.unit_price,
                "price_for_all": part.unit_price * part.quantity if part.quantity > 1 else None,
            }
            for part in parts
        ],
    }


def _difference(amount: int, version: int) -> str:
    if amount == 0:
        return f"same price as version {version}"
    return f"{abs(amount)} VND {'more' if amount > 0 else 'less'} than version {version}"
