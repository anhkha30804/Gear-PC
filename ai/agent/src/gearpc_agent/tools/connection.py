"""Opens connections to the MCP server."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from pydantic import SecretStr

# The gateway sets the real, shorter limit for a whole call.
HTTP_TIMEOUT_SECONDS = 10


def connect(url: str, access_token: SecretStr | None) -> Client:
    """The token travels as a header, where neither the LLM nor a log of the arguments can see it."""
    if access_token is None:
        return Client(url)
    return Client(_with_token(url, access_token))


@asynccontextmanager
async def _with_token(url: str, access_token: SecretStr) -> AsyncIterator[Any]:
    headers = {"Authorization": f"Bearer {access_token.get_secret_value()}"}
    async with (
        httpx2.AsyncClient(headers=headers, timeout=HTTP_TIMEOUT_SECONDS) as http,
        streamable_http_client(url, http_client=http) as streams,
    ):
        yield streams
