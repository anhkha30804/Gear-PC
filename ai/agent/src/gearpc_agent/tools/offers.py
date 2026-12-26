"""Offering to save a build or to fill the cart. The agent runs this tool itself and it writes nothing."""

from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field, ValidationError

from gearpc_agent.context.builds import ActiveBuild, BuildCard
from gearpc_agent.context.offers import (
    SAVE_BUILD,
    Action,
    CannotOfferError,
    Offer,
    build_to_cart,
    products_to_cart,
    to_save,
)
from gearpc_agent.tools.builds import GET_BUILDS, NO_BUILD_YET
from gearpc_agent.tools.gateway import ToolDefinition, ToolOutcome

GET_PRODUCTS = "get_products"
MAX_PRODUCTS = 8
MAX_QUANTITY = 20


class OfferArguments(BaseModel):
    action: Action
    version: Annotated[int | None, Field(ge=1)] = None
    product_ids: Annotated[list[UUID], Field(max_length=MAX_PRODUCTS)] = []
    quantity: Annotated[int, Field(ge=1, le=MAX_QUANTITY)] = 1
    name: Annotated[str | None, Field(max_length=100)] = None


OFFER_ACTION = ToolDefinition(
    name="offer_action",
    description=(
        "Show the customer a card with a button to save a PC build or to add products to their cart. Call it"
        " when they ask to save, keep, buy or add something, also for a build made in this same message. It"
        " saves and adds nothing by itself: only the customer's click does."
    ),
    parameters={
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["save_build", "add_to_cart"]},
            "version": {
                "type": "integer",
                "description": "The number of the build, 2 for 'bộ 2'. Leave out for the one under"
                " discussion, and for single products.",
            },
            "product_ids": {
                "type": "array",
                "items": {"type": "string", "format": "uuid"},
                "description": "Only to add single products to the cart. Leave out for a whole build.",
            },
            "quantity": {
                "type": "integer",
                "description": "How many of each single product. Leave out for a whole build.",
            },
            "name": {
                "type": "string",
                "description": "What the customer wants to call the saved build, only if they said it.",
            },
        },
        "required": ["action"],
    },
)


def look_up(arguments: dict[str, Any], active: ActiveBuild | None) -> tuple[str, dict[str, Any]]:
    """The tool that reads what the card will show, with its arguments."""
    wanted = _parse(arguments)
    if wanted.action != SAVE_BUILD and wanted.product_ids and not _is_whole(active, wanted.product_ids):
        return GET_PRODUCTS, {"product_ids": [str(id_) for id_ in wanted.product_ids]}
    if active is None:
        raise CannotOfferError(NO_BUILD_YET)
    return GET_BUILDS, {"build_id": str(active.build_id), "versions": [wanted.version or active.version]}


def make_offer(arguments: dict[str, Any], found: ToolOutcome, turn_id: str) -> Offer:
    wanted = _parse(arguments)
    if found.data is None:
        raise CannotOfferError(found.error)
    if "products" in found.data:
        return products_to_cart(found.data["products"], wanted.quantity, turn_id)
    card = BuildCard.model_validate(found.data["builds"][0])
    if wanted.action == SAVE_BUILD:
        return to_save(card, (wanted.name or "").strip() or None, turn_id)
    return build_to_cart(card, turn_id)


def _parse(arguments: dict[str, Any]) -> OfferArguments:
    try:
        return OfferArguments.model_validate(arguments)
    except ValidationError as exc:
        problems = "; ".join(f"{error['loc'][0]}: {error['msg']}" for error in exc.errors())
        raise CannotOfferError(f"No card. {problems}") from exc


def _is_whole(active: ActiveBuild | None, ids: list[UUID]) -> bool:
    """The LLM sometimes lists every part of the build, which would lose how many of each it has."""
    return active is not None and set(ids) == {part.id for part in active.parts if part.id}
