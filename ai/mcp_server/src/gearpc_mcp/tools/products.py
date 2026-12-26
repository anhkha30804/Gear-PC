"""Finding products and reading their details. Descriptions here are what the LLM reads to choose a tool."""

import asyncio
import logging
import math
from typing import Annotated, Any, Literal
from uuid import UUID

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from gearpc_mcp.backend.catalog import BackendUnavailableError, Catalog
from gearpc_mcp.tools.chips import ChipMaker, chip_maker, maker_of, names_a_card

logger = logging.getLogger(__name__)

MAX_SEARCH_RESULTS = 10
DEFAULT_SEARCH_RESULTS = 5
# Enough for every part of a PC, so that one call gives the total price.
MAX_PRODUCTS_PER_CALL = 8
MAX_BRANDS_LISTED = 40
# Sold-out products are dropped after a price-sorted page is read, so read a few more than asked for.
BROWSE_EXTRA_FACTOR = 3
# The most the shop returns at once.
BROWSE_PAGE = 100
SEARCH_PAGE = 50
# Read at the moment it is needed; the same advice in the system prompt was not followed.
NOTHING_FOUND = (
    "Nothing matches. To offer alternatives, search the same class in the newer and in the older generation"
    " (for RTX 4060: RTX 5060, then RTX 3060), not other models of the generation that is missing. Or drop"
    " the query and use part_type with a price range."
)
NO_USEFUL_ORDER = (
    "Without a query or max_price these come in no useful order. For a recommendation, search again with one."
)
NO_SPECIFICATIONS = "No specifications here. For size, power, memory and the like, call get_products."
UNAVAILABLE = "The shop's data is unavailable right now. Tell the customer you cannot check it at the moment."

# The shop's hardware types that customers ask for, in lower case.
PartType = Literal[
    "cpu",
    "mainboard",
    "ram",
    "gpu",
    "psu",
    "case",
    "cooler",
    "ssd",
    "hdd",
    "monitor",
    "mouse",
    "keyboard",
    "headset",
    "prebuilt_pc",
]


class ProductSummary(BaseModel):
    """What both tools return, enough to show the product as a card."""

    id: UUID
    name: str
    slug: str
    image_url: str | None
    brand: str | None
    price_from: int | None = Field(description="VND. Null: the shop has not published a price.")
    price_to: int | None
    in_stock: bool


class ProductHit(ProductSummary):
    category: str | None


class SearchResult(BaseModel):
    total_found: int
    products: list[ProductHit]
    hint: str | None = None


class Variant(BaseModel):
    id: UUID
    options: list[str]
    price: int | None = Field(description="VND. Null: the shop has not published a price.")
    stock: int
    warranty_months: int | None


class Product(ProductSummary):
    part_type: str | None
    variants: list[Variant]
    specifications: dict[str, Any]


class ProductDetails(BaseModel):
    products: list[Product]
    total_price: int | None = Field(
        description="VND, the lowest price of each product added up. Null when a product or price is missing."
    )
    not_found: list[UUID]


def register(server: MCPServer, catalog: Catalog) -> None:
    @server.tool()
    async def search_products(
        query: Annotated[
            str | None,
            Field(
                max_length=200,
                description="Model or key specs, for example 'rtx 5060' or 'AM5 DDR5'."
                " No prices or full sentences.",
            ),
        ] = None,
        part_type: Annotated[
            PartType | None,
            Field(
                description="Set it whenever the kind of product is known, also from a model name:"
                " 'RTX 4060' alone means gpu. Without it, prebuilt PCs containing the part are mixed in."
            ),
        ] = None,
        brand: Annotated[
            str | None,
            Field(
                max_length=100,
                description="Manufacturer, for example 'AMD' or 'MSI'; of a card also who makes the chip."
                " Set it whenever the customer names one and keep it out of the query.",
            ),
        ] = None,
        min_price: Annotated[int | None, Field(ge=0, description="VND")] = None,
        max_price: Annotated[
            int | None,
            Field(
                ge=1, description="VND. Without a query, the best that fits comes first: the most expensive."
            ),
        ] = None,
        in_stock_only: bool = True,
        sort: Literal["relevance", "price_asc", "price_desc"] = "relevance",
        limit: Annotated[int, Field(ge=1, le=MAX_SEARCH_RESULTS)] = DEFAULT_SEARCH_RESULTS,
    ) -> SearchResult:
        """Search products sold by GearPC, with current prices and stock. Returns no specifications:
        call get_products for those."""
        if not query and not part_type and not brand:
            raise ToolError("Give at least a query, a part_type or a brand.")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ToolError("min_price is above max_price.")
        try:
            maker = chip_maker(brand) if brand else None
            if maker and part_type is None and query and names_a_card(query):
                part_type = "gpu"
            if part_type != "gpu":
                maker = None
            category_id = await catalog.category_id(part_type.upper()) if part_type else None
            if part_type and category_id is None:
                raise ToolError(f"The shop has no category for {part_type}.")
            filters = {
                "categoryId": category_id,
                "brandId": await brand_id(catalog, brand, category_id) if brand and not maker else None,
                # The shop stores an unpublished price as 0, which would pass as the cheapest.
                "minPrice": max(min_price or 0, 1) if max_price or min_price or sort != "relevance" else None,
                "maxPrice": max_price,
            }
            filters = {name: value for name, value in filters.items() if value is not None}
            if sort == "relevance" and not query and (max_price or maker):
                # With nothing to be relevant to, the shop would put its weakest products first.
                sort = "price_desc"
            if maker:
                result = await _by_chip_maker(catalog, maker, query, filters, in_stock_only, limit, sort)
            elif sort == "relevance":
                result = await _by_relevance(catalog, query, filters, in_stock_only, limit)
            else:
                result = await _by_price(catalog, query, filters, in_stock_only, limit, sort)
            if not result.products:
                result.hint = NOTHING_FOUND
            elif not query and sort == "relevance":
                result.hint = NO_USEFUL_ORDER
            else:
                result.hint = NO_SPECIFICATIONS
            return result
        except BackendUnavailableError as exc:
            logger.warning("search_products: %s", exc)
            raise ToolError(UNAVAILABLE) from exc

    @server.tool()
    async def get_products(
        product_ids: Annotated[list[UUID], Field(min_length=1, max_length=MAX_PRODUCTS_PER_CALL)],
    ) -> ProductDetails:
        """Specifications, current price, stock and warranty of up to 8 products,
        and the total price of one of each. Use it to answer about
        one product or to compare several. The ids must come from search_products."""
        ids = list(dict.fromkeys(product_ids))
        try:
            found = await asyncio.gather(*(catalog.product(product_id) for product_id in ids))
        except BackendUnavailableError as exc:
            logger.warning("get_products: %s", exc)
            raise ToolError(UNAVAILABLE) from exc
        products = [_to_product(product) for product in found if product]
        prices = [product.price_from for product in products if product.price_from is not None]
        return ProductDetails(
            products=products,
            total_price=sum(prices) if len(prices) == len(ids) else None,
            not_found=[id_ for id_, product in zip(ids, found, strict=True) if not product],
        )


async def brand_id(catalog: Catalog, name: str, category_id: str | None) -> str:
    """Tells the LLM which brands there are when it names another one."""
    brands = await catalog.brands(category_id)
    for brand in brands:
        if brand["name"].casefold() == name.strip().casefold():
            return str(brand["id"])
    known = ", ".join(sorted(brand["name"] for brand in brands)[:MAX_BRANDS_LISTED])
    raise ToolError(f"The shop has no such brand here. Brands it has: {known}")


async def _by_relevance(
    catalog: Catalog, query: str | None, filters: dict[str, Any], in_stock_only: bool, limit: int
) -> SearchResult:
    params = {**filters, "size": limit, "inStockOnly": in_stock_only}
    if query:
        params["q"] = query
    page = await catalog.search(params)
    return SearchResult(
        total_found=page["totalElements"],
        products=[_to_hit(item, in_stock=item["inStock"]) for item in page["content"]],
    )


async def _by_price(
    catalog: Catalog, query: str | None, filters: dict[str, Any], in_stock_only: bool, limit: int, sort: str
) -> SearchResult:
    params = {**filters, "sort": sort, "page": 0, "limit": limit * BROWSE_EXTRA_FACTOR}
    if query:
        params["keyword"] = query
    page = await catalog.browse(params)
    hits = [_to_hit(item, in_stock=(item["totalQuantity"] or 0) > 0) for item in page["items"]]
    return SearchResult(
        total_found=page["totalElements"],
        products=[hit for hit in hits if hit.in_stock or not in_stock_only][:limit],
    )


async def _by_chip_maker(
    catalog: Catalog,
    maker: ChipMaker,
    query: str | None,
    filters: dict[str, Any],
    in_stock_only: bool,
    limit: int,
    sort: str,
) -> SearchResult:
    """The shop cannot filter by it: read all the cards that fit otherwise and keep those with such a chip."""
    if sort == "relevance":
        found = (await _by_relevance(catalog, query, filters, in_stock_only, SEARCH_PAGE)).products
    else:
        params = {**filters, "minPrice": filters.get("minPrice", 1), "sort": sort, "limit": BROWSE_PAGE}
        if query:
            params["keyword"] = query
        first = await catalog.browse({**params, "page": 0})
        pages = range(1, math.ceil(first["totalElements"] / BROWSE_PAGE))
        rest = await asyncio.gather(*(catalog.browse({**params, "page": page}) for page in pages))
        items = [item for page in (first, *rest) for item in page["items"]]
        hits = [_to_hit(item, in_stock=(item["totalQuantity"] or 0) > 0) for item in items]
        found = [hit for hit in hits if hit.in_stock or not in_stock_only]
    cards = [hit for hit in found if maker_of(hit.name) == maker]
    return SearchResult(total_found=len(cards), products=cards[:limit])


def _to_hit(item: dict[str, Any], *, in_stock: bool) -> ProductHit:
    return ProductHit(
        id=item["id"],
        name=item["name"],
        slug=item["seoName"],
        image_url=item["mainImageUrl"],
        brand=item["brandName"],
        category=item["categoryName"],
        price_from=item["minPrice"] or None,
        price_to=item["maxPrice"] or None,
        in_stock=in_stock,
    )


def summary(product: dict[str, Any]) -> ProductSummary:
    """Of a product as the catalog returns it in full."""
    variants = [variant for variant in product["variants"] if variant["status"] == "ACTIVE"]
    prices = [variant["price"] for variant in variants if variant["price"]]
    return ProductSummary(
        id=product["id"],
        name=product["name"],
        slug=product["seoName"],
        image_url=next((image["url"] for image in product["images"] or [] if image["main"]), None),
        brand=product["brandName"],
        price_from=min(prices, default=None),
        price_to=max(prices, default=None),
        in_stock=any((variant["quantity"] or 0) > 0 for variant in variants),
    )


def _to_product(product: dict[str, Any]) -> Product:
    """Leaves out the description: it is long and could carry text posing as instructions."""
    return Product(
        **summary(product).model_dump(),
        part_type=(product["hardwareType"] or "").lower() or None,
        variants=[
            Variant(
                id=variant["id"],
                options=[_option_text(option) for option in variant["options"] or []],
                price=variant["price"] or None,
                stock=variant["quantity"] or 0,
                warranty_months=variant["warrantyMonths"],
            )
            for variant in product["variants"]
            if variant["status"] == "ACTIVE"
        ],
        specifications=product["specifications"] or {},
    )


def _option_text(option: dict[str, Any]) -> str:
    return f"{option['name']}: {option['value']}"
