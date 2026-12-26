"""The customer's cart, as the LLM reads it."""

from typing import Any
from uuid import UUID

from gearpc_agent.context.builds import vnd
from gearpc_agent.context.products import ProductBook


def cart_for_model(data: dict[str, Any], products: ProductBook) -> tuple[ProductBook, dict[str, Any]]:
    lines = data["lines"]
    if not lines:
        return products, {"cart": "The cart is empty."}
    products = products.with_names(
        {UUID(str(line["product_id"])): line["name"] for line in lines if line["product_id"] and line["name"]}
    )
    shown = [
        {
            "code": products.code_of(UUID(str(line["product_id"]))) if line["product_id"] else None,
            "name": line["name"] or "a product the shop no longer has",
            "options": line["options"],
            "quantity": line["quantity"],
            "unit_price": vnd(line["unit_price"]),
            "line_total": vnd(line["line_total"]),
            "cannot_be_bought_now": None if line["available"] else True,
        }
        for line in lines
    ]
    return products, {"cart": shown, "total_price": vnd(data["total_price"])}
