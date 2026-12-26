"""What the assistant may only offer: the customer's click on the card saves the build or fills the cart."""

import re
from collections.abc import Sequence
from typing import Any, Literal
from uuid import NAMESPACE_OID, UUID, uuid5

from pydantic import BaseModel, ConfigDict

from gearpc_agent.context.builds import BuildCard, fit_in_words, vnd

SAVE_BUILD = "save_build"
ADD_TO_CART = "add_to_cart"
NO_CARD = (
    "The answer shows no card with a button yet. If the customer may want to save or add something, call"
    " offer_action now, before you answer; without that call, do not mention a button."
)
_ONCE_MORE = re.compile(r"\b(nữa|another|more|again|second)\b", re.IGNORECASE)
type Action = Literal["save_build", "add_to_cart"]


class CannotOfferError(Exception):
    """The message is for the LLM."""


class OfferItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    product_id: UUID
    variant_id: UUID
    name: str
    quantity: int
    # VND, when the offer was made.
    unit_price: int


class Offer(BaseModel):
    """A card with a button. Everything on it comes from the backend, never from what the LLM wrote. The
    website carries it out with the customer's own token: a build is saved by `build_id` and `version_id`,
    `items` go to the cart with `id` as the idempotency key and `total_price` as the expected total."""

    model_config = ConfigDict(frozen=True)

    # The same for the same offer in the same turn, so that a retried turn cannot fill the cart twice.
    id: UUID
    action: Action
    build_id: UUID | None = None
    version_id: UUID | None = None
    version: int | None = None
    # What the customer calls the build they save.
    name: str | None = None
    # Only for the cart.
    items: list[OfferItem] = []
    total_price: int
    # Parts the customer has already: shown, never bought.
    owned: list[str] = []
    verdict: str | None = None
    checks: list[str] = []


def to_save(card: BuildCard, name: str | None, turn_id: str) -> Offer:
    return Offer(
        id=_id(turn_id, SAVE_BUILD, card.version_id, name),
        action="save_build",
        name=name,
        total_price=card.total_price,
        **_about(card),
    )


def build_to_cart(card: BuildCard, turn_id: str) -> Offer:
    to_buy = [part for part in card.parts if not part.owned]
    items = [
        OfferItem(
            product_id=part.product_id,
            variant_id=part.variant_id,
            name=part.name,
            quantity=part.quantity,
            unit_price=part.current_unit_price,
        )
        for part in to_buy
        if part.product_id and part.variant_id and part.current_unit_price and part.available
    ]
    missing = [part.name for part in to_buy if part.name not in {item.name for item in items}]
    if missing or not items:
        raise CannotOfferError(
            f"No card: these parts cannot be bought now: {', '.join(missing)}. Tell the customer, and offer"
            " to replace them with change_build."
        )
    return Offer(
        id=_id(turn_id, ADD_TO_CART, card.version_id),
        action="add_to_cart",
        items=items,
        total_price=_total(items),
        **_about(card),
    )


def products_to_cart(products: Sequence[dict[str, Any]], quantity: int, turn_id: str) -> Offer:
    """`products` as get_products returned them."""
    items = []
    for product in products:
        buyable = [variant for variant in product["variants"] if variant["price"] and variant["stock"] > 0]
        if not buyable:
            raise CannotOfferError(f"No card: {product['name']} cannot be bought now. Offer another one.")
        chosen = min(buyable, key=lambda variant: variant["price"])
        if chosen["stock"] < quantity:
            raise CannotOfferError(f"No card: only {chosen['stock']} of {product['name']} in stock.")
        options = ", ".join(chosen["options"]) if len(product["variants"]) > 1 else ""
        items.append(
            OfferItem(
                product_id=product["id"],
                variant_id=chosen["id"],
                name=f"{product['name']} ({options})" if options else product["name"],
                quantity=quantity,
                unit_price=chosen["price"],
            )
        )
    if not items:
        raise CannotOfferError("No card: these products are no longer sold. Search again.")
    ids = sorted(f"{item.variant_id} x{item.quantity}" for item in items)
    return Offer(
        id=_id(turn_id, ADD_TO_CART, *ids), action="add_to_cart", items=items, total_price=_total(items)
    )


def same_as_before(offer: Offer, shown: Sequence[Offer], message: str) -> Offer:
    """The card already shown, if this one says the same: under one id, pressing both adds once. Unless the
    customer asks for one more."""
    if _ONCE_MORE.search(message):
        return offer
    earlier = (other for other in shown if other.model_copy(update={"id": offer.id}) == offer)
    return next(earlier, offer)


def offer_for_model(offer: Offer) -> dict[str, Any]:
    what = f"bộ {offer.version}" if offer.version else ", ".join(item.name for item in offer.items)
    saves = offer.action == SAVE_BUILD
    where = "saved" if saves else "in the cart"
    must_say = [f"that it is NOT {where} yet, only once they press the button on the card below"]
    if not saves:
        must_say.append("if they asked to order or pay: that you cannot, they do it on the website")
    if offer.verdict not in (None, "verified"):
        must_say.append(fit_in_words(offer.verdict, offer.checks))
    return {
        "card_shown": f"{'Save' if saves else 'Add to the cart'}: {what}",
        "total_price": vnd(offer.total_price),
        "not_bought_because_owned": offer.owned if not saves else [],
        # A list of what to say: left as separate facts, the LLM skipped all but the first.
        "your_answer_must_say": must_say,
    }


def _about(card: BuildCard) -> dict[str, Any]:
    return {
        "build_id": card.build_id,
        "version_id": card.version_id,
        "version": card.version,
        "owned": [part.name for part in card.parts if part.owned],
        "verdict": card.verdict,
        "checks": card.checks,
    }


def _total(items: Sequence[OfferItem]) -> int:
    return sum(item.unit_price * item.quantity for item in items)


def _id(turn_id: str, *content: object) -> UUID:
    return uuid5(NAMESPACE_OID, " ".join(str(part) for part in (turn_id, *content)))
