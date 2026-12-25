from typing import Any

import pytest
from fakes import listed

from gearpc_agent.context.products import (
    ProductBook,
    ProductCard,
    UnknownCodeError,
    describe_earlier,
    schema_with_codes,
)


def book_with(*products: dict[str, Any]) -> ProductBook:
    return ProductBook().with_codes({"products": list(products)})[0]


def test_result_for_the_model_has_codes_and_no_ids() -> None:
    a, b = listed("A", variants=[{"id": "variant-id", "price": 5}]), listed("B")
    book, shown = ProductBook().with_codes({"total_found": 2, "products": [a, b], "not_found": []})
    assert [product["code"] for product in shown["products"]] == ["p1", "p2"]
    assert shown["products"][0]["variants"] == [{"price": 5}]
    assert shown["total_found"] == 2
    for hidden in (a["id"], b["id"], "variant-id", a["image_url"], '"slug"'):
        assert hidden not in str(shown)
    assert "id" in a  # the caller's data is untouched

    # The same product keeps its code in later results.
    again, shown = book.with_codes({"products": [b, listed("C")], "not_found": [a["id"]]})
    assert [product["code"] for product in shown["products"]] == ["p2", "p3"]
    assert shown["not_found"] == ["p1"]
    assert again.with_ids({"product_ids": ["p2", " P1 "]}) == {"product_ids": [b["id"], a["id"]]}


@pytest.mark.parametrize(
    "code", ["p0", "p2", "p", "", "msi-rtx-5060", "01a119fe-8df5-7847-a89c-0f6eebdd0e70"]
)
def test_unknown_code_is_refused(code: str) -> None:
    with pytest.raises(UnknownCodeError):
        book_with(listed("A")).with_ids({"product_ids": [code]})


def test_other_arguments_pass_unchanged() -> None:
    assert ProductBook().with_ids({"query": "p1"}) == {"query": "p1"}


def test_products_named_in_an_answer_in_its_order() -> None:
    short, long, other = listed("Card  RTX 5060 OC"), listed("Card RTX 5060 OC WHITE"), listed("RTX 3050")
    book = book_with(short, long, other)

    def names(text: str) -> list[str]:
        return [card.name for card in book.named_in(text)]

    # The longer name contains the shorter one, which is not named here.
    assert names("take the **card RTX 5060 OC white**") == ["Card RTX 5060 OC WHITE"]
    assert names("Card RTX 5060 OC WHITE beats\nCard RTX 5060 OC") == [
        "Card RTX 5060 OC WHITE",
        "Card  RTX 5060 OC",
    ]
    assert names("nothing fits") == []


def test_later_lookup_replaces_the_price_on_the_card() -> None:
    old = listed("A", price_from=1)
    book, _ = book_with(old).with_codes({"products": [{**old, "price_from": 2}]})
    assert [card.price_from for card in book.named_in("A")] == [2]


def test_earlier_products_get_codes_but_no_cards() -> None:
    a, b = (ProductCard.model_validate(listed(name)) for name in "AB")
    book, text = describe_earlier(ProductBook(), [(1, [a, b]), (2, []), (3, [b])])
    assert text.splitlines() == [
        "p1 = A",
        "p2 = B",
        "Answer 1 named, in this order: p1, p2",
        "Answer 3 named, in this order: p2",
    ]
    assert book.with_ids({"product_ids": ["p2"]}) == {"product_ids": [str(b.id)]}
    # Its price has not been looked up again, so it must not be shown.
    assert book.named_in("A") == []


def test_schema_asks_for_codes() -> None:
    schema = {
        "properties": {
            "product_ids": {"type": "array", "maxItems": 4, "items": {"type": "string", "format": "uuid"}}
        }
    }
    changed = schema_with_codes(schema)["properties"]["product_ids"]
    assert changed["maxItems"] == 4
    assert "format" not in changed["items"]


def test_codes_are_taken_out_of_the_answer() -> None:
    book = book_with(listed("RTX 5060"), listed("Crucial P3"))
    assert book.without_codes("RTX 5060 (p1), Crucial P3 [p2].") == "RTX 5060, Crucial P3."
    assert book.without_codes("| p1 | p2 |") == "| RTX 5060 | Crucial P3 |"
    assert book.without_codes("- p1 = RTX 5060\n- p2: Crucial P3") == "- RTX 5060\n- Crucial P3"
    assert book.without_codes("Quadro p400, p3 and (p9)") == "Quadro p400, p3 and (p9)"


def test_shortened_name_is_recognised_unless_it_fits_two_products() -> None:
    gpu = listed("Card màn hình MSI RTX 5060 8GB VENTUS 2X OC WHITE")
    boxed = listed("CPU AMD Ryzen 5 7500F (3.7 GHz / AM5)")
    tray = listed("CPU AMD Ryzen 5 7500F - TRAY NEW (3.7 GHz / AM5)")
    book = book_with(gpu, boxed, tray)

    def names(text: str) -> list[str]:
        return [card.name for card in book.named_in(text)]

    assert names("| MSI RTX 5060 8GB VENTUS 2X OC WHITE |") == [gpu["name"]]
    assert names("AMD Ryzen 5 7500F - TRAY NEW, 3.980.000đ") == [tray["name"]]
    assert names("CPU AMD Ryzen 5 7500F") == []
    assert names("8GB VENTUS 2X OC") == []
