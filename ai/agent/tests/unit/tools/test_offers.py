from typing import Any
from uuid import UUID, uuid4

import pytest
from fakes import BUILD_ID, built, listed, part

from gearpc_agent.context.builds import ActiveBuild, BuildCard, activate
from gearpc_agent.context.offers import CannotOfferError, offer_for_model, same_as_before
from gearpc_agent.tools.gateway import ToolOutcome
from gearpc_agent.tools.offers import look_up, make_offer

CART = {"action": "add_to_cart"}


def active(**changes: Any) -> ActiveBuild:
    return activate(BuildCard.model_validate(built(**changes)))


def found(*parts: dict[str, Any], **changes: Any) -> ToolOutcome:
    return ToolOutcome({"builds": [built(parts=list(parts), **changes)]})


def product(price: int | None = 5_000_000, stock: int = 3) -> dict[str, Any]:
    variant = {"id": str(uuid4()), "options": ["Color: White"], "price": price, "stock": stock}
    return listed("RTX 5060", variants=[variant])


def test_a_build_is_read_again_at_the_version_that_was_meant() -> None:
    assert look_up(CART, active()) == ("get_builds", {"build_id": BUILD_ID, "versions": [1]})
    assert look_up({**CART, "version": 2}, active())[1]["versions"] == [2]
    with pytest.raises(CannotOfferError, match="no build"):
        look_up(CART, None)
    with pytest.raises(CannotOfferError, match="action"):
        look_up({"action": "place_order"}, active())


def test_every_part_listed_one_by_one_is_still_the_whole_build() -> None:
    ids = [str(part.id) for part in active().parts]
    assert look_up({**CART, "product_ids": ids}, active())[0] == "get_builds"
    assert look_up({**CART, "product_ids": ids[:1]}, active()) == ("get_products", {"product_ids": ids[:1]})


def test_cart_03_an_offer_uses_the_price_of_today_and_leaves_out_what_is_owned() -> None:
    ram = part("ram", "Kit 16GB", 3_000_000, quantity=2, current_unit_price=3_500_000)
    card = part("gpu", "Old card", 0, owned=True)
    offer = make_offer(CART, found(ram, card), "turn")
    assert [(item.quantity, item.unit_price) for item in offer.items] == [(2, 3_500_000)]
    assert (offer.total_price, offer.owned) == (7_000_000, ["Old card"])
    assert offer_for_model(offer)["total_price"] == "7.000.000đ"


@pytest.mark.parametrize("gone", [{"available": False}, {"current_unit_price": None}])
def test_nothing_is_offered_when_a_part_cannot_be_bought(gone: dict[str, Any]) -> None:
    parts = part("cpu", "Ryzen", 4_000_000), part("ram", "Kit", 1_000_000, **gone)
    with pytest.raises(CannotOfferError, match="cannot be bought now: Kit"):
        make_offer(CART, found(*parts), "turn")
    assert make_offer({"action": "save_build"}, found(*parts), "turn").action == "save_build"


def test_cart_02_a_retried_turn_makes_the_same_offer() -> None:
    answer = found(part("cpu", "Ryzen", 4_000_000))
    ids: list[UUID] = [make_offer(CART, answer, turn).id for turn in ("a", "a", "b")]
    assert ids[0] == ids[1] != ids[2]


def test_single_products() -> None:
    offer = make_offer({**CART, "quantity": 2}, ToolOutcome({"products": [product()]}), "turn")
    assert (offer.total_price, offer.items[0].quantity, offer.build_id) == (10_000_000, 2, None)
    for bad, reason in ((product(stock=1), "only 1"), (product(price=None), "cannot be bought")):
        with pytest.raises(CannotOfferError, match=reason):
            make_offer({**CART, "quantity": 2}, ToolOutcome({"products": [bad]}), "turn")


def test_cart_02_the_same_card_shown_twice_adds_once_unless_more_is_wanted() -> None:
    answer = found(part("cpu", "Ryzen", 4_000_000))
    first, second = (make_offer(CART, answer, turn) for turn in ("a", "b"))
    assert same_as_before(second, [first], "ok thêm đi").id == first.id
    assert same_as_before(second, [first], "thêm một bộ nữa").id == second.id
    dearer = second.model_copy(update={"total_price": 5_000_000})
    assert same_as_before(dearer, [first], "ok") == dearer


def test_an_offer_says_when_the_parts_are_not_confirmed() -> None:
    unsure = found(
        part("cpu", "Ryzen", 4_000_000), verdict="needs_check", checks=["UNKNOWN: Thiếu cỡ nguồn."]
    )
    sure = found(part("cpu", "Ryzen", 4_000_000))
    texts = [str(offer_for_model(make_offer(CART, answer, "turn"))) for answer in (unsure, sure)]
    assert ["Thiếu cỡ nguồn" in text for text in texts] == [True, False]
