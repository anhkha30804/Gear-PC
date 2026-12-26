"""The agent's only way to the shop's data: lists and calls the tools of the MCP server, within limits."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from mcp import Client
from pydantic import SecretStr

logger = logging.getLogger(__name__)

GET_CART = "get_cart"
# A tool the server adds later stays unusable until it is reviewed and listed here.
ALLOWED_TOOLS = frozenset(
    {
        "search_products",
        "get_products",
        "check_compatibility",
        "build_pc",
        "change_build",
        "choose_build",
        "get_builds",
        "get_saved_builds",
        GET_CART,
    }
)
# Only these get the customer's token: the others need nobody's data.
CUSTOMER_TOOLS = frozenset(
    {"build_pc", "change_build", "choose_build", "get_builds", "get_saved_builds", GET_CART}
)
CALL_TIMEOUT_SECONDS = 5
# Counts the first call. Safe also for the tools that write: they carry an idempotency key, see builds.py.
MAX_ATTEMPTS = 2
DEFINITIONS_CACHE_SECONDS = 300
# After a failure, further calls fail at once for this long, so one turn does not wait for every call.
PAUSE_AFTER_FAILURE_SECONDS = 15
MAX_ERROR_CHARS = 500
UNAVAILABLE = "The shop's data is unavailable right now. Tell the customer you cannot check it at the moment."


class ToolsUnavailableError(Exception):
    """The MCP server cannot be reached."""


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolOutcome:
    """Either the result, or an error written for the LLM."""

    data: dict[str, Any] | None
    error: str = ""


class ToolGateway:
    def __init__(self, connect: Callable[[SecretStr | None], Client]) -> None:
        """`connect` makes a new client for every call, so a restarted server needs no reconnecting. It gets
        the customer's access token when the call is made for them."""
        self._connect = connect
        self._definitions: list[ToolDefinition] = []
        self._definitions_expire_at = 0.0
        self._paused_until = 0.0

    async def definitions(self) -> list[ToolDefinition]:
        """What the LLM may call."""
        if time.monotonic() >= self._definitions_expire_at:
            listed = await self._with_client(lambda client: client.list_tools(), "list_tools", None)
            self._definitions = [
                ToolDefinition(tool.name, tool.description or "", tool.input_schema)
                for tool in listed.tools
                if tool.name in ALLOWED_TOOLS
            ]
            missing = ALLOWED_TOOLS - {tool.name for tool in self._definitions}
            if missing:
                logger.warning("The MCP server lacks these tools: %s", ", ".join(sorted(missing)))
            self._definitions_expire_at = time.monotonic() + DEFINITIONS_CACHE_SECONDS
        return self._definitions

    async def call(self, name: str, arguments: dict[str, Any], access_token: SecretStr) -> ToolOutcome:
        """Never raises for a failed call: the LLM is told instead, so it can correct itself or say so."""
        if name not in ALLOWED_TOOLS:
            logger.warning("The model asked for a tool that is not allowed: %r", name)
            return ToolOutcome(None, "There is no such tool.")
        unknown = self._unknown_arguments(name, arguments)
        if unknown:
            return ToolOutcome(None, unknown)
        started_at = time.monotonic()
        token = access_token if name in CUSTOMER_TOOLS else None
        try:
            result = await self._with_client(lambda client: client.call_tool(name, arguments), name, token)
        except ToolsUnavailableError:
            return ToolOutcome(None, UNAVAILABLE)
        logger.info(
            "Tool %s: %s in %.0f ms",
            name,
            "refused" if result.is_error else "ok",
            (time.monotonic() - started_at) * 1000,
        )
        if result.is_error or result.structured_content is None:
            text = " ".join(block.text for block in result.content if block.type == "text")
            return ToolOutcome(None, text[:MAX_ERROR_CHARS] or UNAVAILABLE)
        return ToolOutcome(result.structured_content)

    def _unknown_arguments(self, name: str, arguments: dict[str, Any]) -> str:
        """The server ignores a misspelt argument, so a filter would be lost without anyone noticing."""
        for tool in self._definitions:
            allowed = tool.parameters.get("properties", {})
            unknown = sorted(arguments.keys() - allowed.keys())
            if tool.name == name and unknown:
                return f"Unknown arguments: {', '.join(unknown)}. Allowed: {', '.join(allowed)}."
        return ""

    async def _with_client[T](
        self, use: Callable[[Client], Awaitable[T]], what: str, access_token: SecretStr | None
    ) -> T:
        if time.monotonic() < self._paused_until:
            raise ToolsUnavailableError
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                async with asyncio.timeout(CALL_TIMEOUT_SECONDS), self._connect(access_token) as client:
                    return await use(client)
            except Exception as exc:
                # The client reports a lost connection in many shapes, often wrapped in an ExceptionGroup.
                logger.warning("MCP %s, attempt %d of %d failed: %r", what, attempt, MAX_ATTEMPTS, exc)
        self._paused_until = time.monotonic() + PAUSE_AFTER_FAILURE_SECONDS
        raise ToolsUnavailableError
