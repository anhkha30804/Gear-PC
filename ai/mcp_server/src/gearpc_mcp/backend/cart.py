"""Reads the customer's cart. Only the customer changes it, by a click on the website."""

from typing import Any

import httpx2

from gearpc_mcp.backend.customer import send


class Cart:
    def __init__(self, http: httpx2.AsyncClient) -> None:
        self._http = http

    async def get(self, authorization: str | None) -> dict[str, Any]:
        return await send(self._http, "GET", "/cart", authorization)
