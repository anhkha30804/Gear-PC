import json
from typing import Any

from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.limits import DEFAULT_LIMITS
from gearpc_agent.tools.compact import compact


def test_empty_fields_go_but_zero_and_false_stay() -> None:
    result: dict[str, Any] = {
        "products": [{"price": None, "stock": 0, "in_stock": False, "options": []}],
        "not_found": [],
    }
    assert compact(result) == '{"products":[{"stock":0,"in_stock":false}]}'


def test_vietnamese_is_not_escaped() -> None:
    assert "Card đồ họa" in compact({"category": "Card đồ họa"})


def test_ctx_06_long_result_drops_whole_products_and_says_so() -> None:
    result = {"total_found": 10, "products": [{"id": no, "name": "x" * 1_500} for no in range(10)]}
    text = compact(result)

    shown = json.loads(text)
    assert estimate_tokens(text) <= DEFAULT_LIMITS.max_tool_result_tokens
    assert [product["id"] for product in shown["products"]] == list(range(len(shown["products"])))
    assert 0 < len(shown["products"]) < 10
    assert shown["omitted_products"] == 10 - len(shown["products"])
    assert shown["total_found"] == 10
    assert len(result["products"]) == 10  # type: ignore[arg-type]  # the caller's copy is untouched


def test_a_single_product_is_never_dropped() -> None:
    assert json.loads(compact({"products": [{"name": "x" * 20_000}]}))["products"]
