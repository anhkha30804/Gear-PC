"""Builds the MCP server and starts it."""

import asyncio
import logging

import httpx2
from mcp.server import MCPServer

from gearpc_mcp.backend.builds import Builds
from gearpc_mcp.backend.cart import Cart
from gearpc_mcp.backend.catalog import Catalog
from gearpc_mcp.config import Settings
from gearpc_mcp.tools import builds, cart, products

# Below the agent's own limit for a tool call, so the agent gets an answer rather than a timeout.
BACKEND_TIMEOUT_SECONDS = 4


def create_server(catalog: Catalog, build_api: Builds, cart_api: Cart) -> MCPServer:
    server = MCPServer(
        "gearpc",
        instructions="The products sold by GearPC, and PC builds made from them. Prices are in VND.",
    )
    products.register(server, catalog)
    builds.register(server, catalog, build_api)
    cart.register(server, cart_api)
    return server


async def serve(settings: Settings) -> None:
    async with httpx2.AsyncClient(base_url=settings.backend_url, timeout=BACKEND_TIMEOUT_SECONDS) as http:
        # Stateless: every call stands alone, so the server can restart or be duplicated freely.
        await create_server(Catalog(http), Builds(http), Cart(http)).run_streamable_http_async(
            host=settings.host, port=settings.port, stateless_http=True, json_response=True
        )


def run() -> None:
    settings = Settings()
    logging.basicConfig(level=settings.log_level)
    asyncio.run(serve(settings))
