"""What a customer wants from the same budget besides the PC: a screen, a keyboard, a mouse, a headset."""

import asyncio
from collections.abc import Iterable, Mapping
from typing import Any, Literal

from pydantic import BaseModel

from gearpc_mcp.backend.catalog import Catalog
from gearpc_mcp.tools.products import ProductSummary

Accessory = Literal["monitor", "keyboard", "mouse", "headset"]
# The most each may cost, as a share of the whole budget: 19% for all four. The rest goes to the PC.
SHARES: dict[Accessory, float] = {"monitor": 0.12, "keyboard": 0.03, "mouse": 0.015, "headset": 0.025}
# How the shop writes the resolution of a screen in its name.
RESOLUTION_IN_NAME = {"1080p": "FHD", "1440p": "2K", "4k": "4K"}
CANDIDATES = 30


class AccessoryPick(ProductSummary):
    kind: Accessory


class Plan(BaseModel):
    picks: list[AccessoryPick]

    @property
    def total(self) -> int:
        return sum(pick.price_from or 0 for pick in self.picks)


async def within_shares(
    catalog: Catalog,
    kinds: Iterable[Accessory],
    budget: int,
    resolution: str | None,
    chosen: Mapping[Accessory, AccessoryPick],
) -> Plan:
    """The best of each kind within its share; the shop has no better measure than the price. The cheapest one
    when nothing costs that little. What the customer chose themselves is kept, whatever it costs."""

    async def pick(kind: Accessory) -> AccessoryPick | None:
        limit = int(budget * SHARES[kind])
        return (
            chosen.get(kind)
            or await _first(catalog, kind, resolution, sort="price_desc", max_price=limit)
            or await _first(catalog, kind, resolution, sort="price_asc")
        )

    return Plan(picks=[found for found in await asyncio.gather(*map(pick, kinds)) if found])


async def cheapest(
    catalog: Catalog,
    kinds: Iterable[Accessory],
    resolution: str | None,
    chosen: Mapping[Accessory, AccessoryPick],
) -> Plan:
    async def pick(kind: Accessory) -> AccessoryPick | None:
        return chosen.get(kind) or await _first(catalog, kind, resolution, sort="price_asc")

    return Plan(picks=[found for found in await asyncio.gather(*map(pick, kinds)) if found])


async def _first(
    catalog: Catalog, kind: Accessory, resolution: str | None, *, sort: str, max_price: int | None = None
) -> AccessoryPick | None:
    # The shop stores an unpublished price as 0.
    filters: dict[str, Any] = {"minPrice": 1, "sort": sort, "page": 0, "limit": CANDIDATES}
    filters["categoryId"] = await catalog.category_id(kind.upper())
    if max_price is not None:
        filters["maxPrice"] = max(max_price, 1)
    if kind == "monitor" and resolution:
        filters["keyword"] = RESOLUTION_IN_NAME[resolution]
    for item in (await catalog.browse(filters))["items"]:
        if (item["totalQuantity"] or 0) > 0 and not _is_a_set(item["name"]):
            return AccessoryPick(
                kind=kind,
                id=item["id"],
                name=item["name"],
                slug=item["seoName"],
                image_url=item["mainImageUrl"],
                brand=item["brandName"],
                price_from=item["minPrice"],
                price_to=item["maxPrice"],
                in_stock=True,
            )
    return None


def _is_a_set(name: str) -> bool:
    """A keyboard sold with a mouse is listed under both kinds, and would be bought twice."""
    words = name.casefold()
    return "bàn phím" in words and "chuột" in words
