import json

import pytest

from gearpc_agent.context.evidence import Quantity, amounts_in, collect, quantities_in


@pytest.mark.parametrize(
    ("text", "amounts"),
    [
        ("giá 14.990.000đ", {14_990_000}),
        ("20,000,000 VND", {20_000_000}),
        ("rẻ hơn 540.000đ", {540_000}),
        ("xung 3.200 MHz", set()),
        ("khoảng 15 triệu", {15_000_000}),
        ("tầm 9tr5", {9_500_000}),
        ("12,5 triệu", {12_500_000}),
        ("20 triệu 2 bộ", {20_000_000}),
    ],
)
def test_amounts_are_read_as_people_write_them(text: str, amounts: set[int]) -> None:
    assert amounts_in(text) == amounts


@pytest.mark.parametrize(
    ("text", "quantity"),
    [
        ("SSD 1TB", Quantity("gb", 1000)),
        ("boost 4.4GHz", Quantity("mhz", 4400)),
        ("bus 3200MT/s", Quantity("mhz", 3200)),
        ("bảo hành 3 năm", Quantity("months", 36)),
        ("6 nhân", Quantity("cores", 6)),
        ("nguồn 650 W", Quantity("w", 650)),
        ("màn 400 nits", Quantity("nits", 400)),
        ("bus 192-bit", Quantity("bit", 192)),
    ],
)
def test_quantities_share_one_unit(text: str, quantity: Quantity) -> None:
    assert quantities_in(text) == [quantity]


def test_what_a_tool_says_is_kept_with_its_product_or_build() -> None:
    card = {
        "name": "RTX 5060",
        "price": 9_000_000,
        "in_stock": True,
        "specifications": {"vram_gb": 8, "gpu_length_mm": "231"},
        "variants": [{"stock": 4, "warranty_months": 36}],
    }
    builds = {"builds": [{"version": 2, "total_price": 20_000_000, "price_compared": "500.000đ less"}]}
    evidence = collect(
        [("get_products", json.dumps({"products": [card]})), ("build_pc", json.dumps(builds))],
        ["dưới 25 triệu"],
        ["RTX 4060"],
    )

    facts = evidence.products["RTX 5060"]
    assert facts.amounts == {9_000_000}
    assert {Quantity("gb", 8), Quantity("mm", 231), Quantity("months", 36)} <= facts.quantities
    assert facts.stocks == {4}
    assert facts.complete
    assert evidence.builds == {2: {20_000_000}}
    assert evidence.differences == {2: {500_000}}
    assert evidence.amounts == {25_000_000}
    assert not evidence.products["RTX 4060"].complete


def test_an_error_is_no_data() -> None:
    evidence = collect([("get_cart", "The shop could not be reached.")], [])
    assert evidence.called == set()


def test_an_empty_cart_is_recognised() -> None:
    assert collect([("get_cart", '{"cart":"The cart is empty."}')], []).cart_is_empty
