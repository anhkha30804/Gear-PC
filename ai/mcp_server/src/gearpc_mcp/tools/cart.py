"""Reading the customer's cart."""

from typing import Any
from uuid import UUID

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import BaseModel, Field

from gearpc_mcp.backend.cart import Cart
from gearpc_mcp.tools.customer import authorization, refusals


class CartLine(BaseModel):
    product_id: UUID | None
    name: str | None = Field(description="Null: the shop no longer has this product.")
    options: str | None
    quantity: int
    unit_price: int | None
    line_total: int | None
    available: bool


class CartContent(BaseModel):
    lines: list[CartLine]
    total_price: int = Field(description="VND, of the available lines.")


def register(server: MCPServer, cart: Cart) -> None:
    @server.tool()
    async def get_cart(ctx: Context[Any, Any]) -> CartContent:
        """What is in the customer's cart now, with today's prices. The only way to know whether something
        was added. Changes nothing."""
        async with refusals("get_cart"):
            answer = await cart.get(authorization(ctx))
        return CartContent(
            lines=[
                CartLine(
                    product_id=item["productId"],
                    name=item["productName"],
                    options=item["variantLabel"],
                    quantity=item["quantity"],
                    # The shop stores an unpublished price as 0.
                    unit_price=item["price"] or None,
                    line_total=item["subtotal"] or None,
                    available=item["available"],
                )
                for item in answer["items"]
            ],
            total_price=answer["subtotalAmount"],
        )
