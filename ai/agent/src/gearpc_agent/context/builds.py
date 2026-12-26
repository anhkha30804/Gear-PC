"""PC builds: the one under discussion, what the customer sees as a card, and what the LLM reads."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from gearpc_agent.context.products import ProductBook

# Words instead of the backend's codes: the LLM copied "verified" into its answers.
_FIT = {
    "verified": "The parts are confirmed to work together.",
    "incomplete": "Parts are missing, so the PC would not run as it is.",
    "incompatible": "These parts do not work together.",
}

NOT_CONFIRMED = (
    "NOT fully confirmed to work together. The answer must say this in a sentence of its own, with what is"
    " not known:"
)
UNKNOWN = "UNKNOWN:"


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
    # Today. None: no longer sold, or an answer saved before this was kept.
    current_unit_price: int | None = None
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


def fit_in_words(verdict: str, checks: Sequence[str]) -> str:
    if verdict in _FIT:
        return _FIT[verdict]
    # Named here once more: among the other checks, the LLM often left them out.
    unknown = " ".join(check.removeprefix(UNKNOWN).strip() for check in checks if check.startswith(UNKNOWN))
    return f"{NOT_CONFIRMED} {unknown}".strip()


def for_model(
    data: dict[str, Any],
    cards: Sequence[BuildCard],
    products: ProductBook,
    *,
    budget: int | None = None,
    new_accessories: bool = True,
) -> tuple[ProductBook, dict[str, Any]]:
    """A tool result for the LLM. `budget`: what the customer has now.
    The first build is shown in full, the others by how they differ from it:
    that is what the customer should hear, and the LLM neither compares nor subtracts reliably."""
    names = {part.product_id: part.name for card in cards for part in card.parts if part.product_id}
    products = products.with_names(names)
    products, accessories, their_total = _accessories(data.get("accessories", []), products)
    builds = [_shown(card, card.parts, products, their_total, budget) for card in cards[:1]]
    for card in cards[1:]:
        first = cards[0]
        same = {(part.part_type, part.name, part.quantity) for part in first.parts}
        different = [part for part in card.parts if (part.part_type, part.name, part.quantity) not in same]
        kinds = {part.part_type for part in card.parts}
        builds.append(
            {
                **_shown(
                    card,
                    different,
                    products,
                    their_total,
                    budget,
                    key=f"parts_unlike_version_{first.version}",
                ),
                "price_compared": _difference(card.total_price - first.total_price, first.version),
                "without": [part.part_type for part in first.parts if part.part_type not in kinds],
            }
        )
    shown = {**data, "minimum_budget": vnd(data.get("minimum_budget")), "builds": builds}
    if accessories:
        shown |= {
            "accessories": accessories,
            "accessories_total": vnd(their_total),
        }
    if accessories and new_accessories:
        shown |= {
            # What to say, not only the facts: the LLM left the accessories out, or called them not included.
            "your_answer_must_say": [
                "that the money covers the PC and these accessories; never say they are not included",
                "the name and price of every accessory",
                *(
                    f"for {build['called']}: {build['total_with_accessories']} for everything"
                    for build in builds[:1]
                ),
            ],
        }
    return products, shown


def _accessories(
    picks: Sequence[dict[str, Any]], products: ProductBook
) -> tuple[ProductBook, list[dict[str, Any]], int]:
    """The book then also has them as cards for the customer."""
    products, _ = products.with_codes({"products": picks})
    shown = [
        {
            "kind": pick.get("kind"),
            "code": products.code_of(UUID(str(pick["id"]))),
            "name": pick["name"],
            "price": vnd(pick["price_from"]),
        }
        for pick in picks
    ]
    return products, shown, sum(pick["price_from"] for pick in picks)


def saved_for_model(
    saved: Sequence[dict[str, Any]], active: ActiveBuild | None, needs: bool
) -> list[dict[str, Any]]:
    """The list of saved builds. `needs`: with what the PC was made for, when one of them is opened."""
    hidden = {"build_id"} if needs else {"build_id", "budget", "main_needs"}
    return [
        {
            **{key: value for key, value in item.items() if key not in hidden},
            "budget": vnd(item["budget"]) if needs else None,
            "total_price": vnd(item["total_price"]),
            "is_the_build_under_discussion": active is not None
            and (str(active.build_id), active.version) == (str(item["build_id"]), item["version"]),
        }
        for item in saved
    ]


def _shown(
    card: BuildCard,
    parts: Sequence[BuildPart],
    products: ProductBook,
    accessories_total: int = 0,
    budget: int | None = None,
    key: str = "parts",
) -> dict[str, Any]:
    changed = card.current_total_price != card.total_price
    # The LLM may not subtract, so "how much is left?" had no answer. The backend leaves the accessories out.
    left = budget - card.total_price - accessories_total if budget is not None else None
    over = card.over_budget_by if left is None else max(-left, 0) or None
    return {
        # A label of its own: with only the number, the LLM called a later version "bộ 1" again.
        "called": f"bộ {card.version}",
        "version": card.version,
        "kind": card.kind,
        "total_price": vnd(card.total_price),
        "total_with_accessories": vnd(card.total_price + accessories_total) if accessories_total else None,
        "total_price_today": (vnd(card.current_total_price) or "a part is no longer sold")
        if changed
        else None,
        "over_budget_by": vnd(over),
        "budget_left": vnd(left) if left is not None and left > 0 else None,
        "cannot_be_bought_now": [part.name for part in card.parts if not part.available],
        "fit": fit_in_words(card.verdict, card.checks),
        "checks": card.checks,
        key: [
            {
                "part_type": part.part_type,
                "code": products.code_of(part.product_id) if part.product_id else None,
                "name": part.name,
                "quantity": part.quantity if part.quantity > 1 else None,
                "unit_price": "owned" if part.owned else vnd(part.unit_price),
                "price_for_all": vnd(part.unit_price * part.quantity) if part.quantity > 1 else None,
            }
            for part in parts
        ],
    }


def vnd(amount: int | None) -> str | None:
    """As the customer reads it: writing 19988000 with dots, the LLM sometimes made it 19.998.000."""
    return None if amount is None else f"{amount:,}đ".replace(",", ".")


def _difference(amount: int, version: int) -> str:
    if amount == 0:
        return f"same price as version {version}"
    return f"{vnd(abs(amount))} {'more' if amount > 0 else 'less'} than version {version}"
