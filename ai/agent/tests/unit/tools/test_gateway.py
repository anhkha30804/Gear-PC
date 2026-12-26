import asyncio
import logging
import time
from collections.abc import Awaitable, Callable

import pytest
from fakes import TOKEN
from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import SecretStr

from gearpc_agent.limits import DEFAULT_LIMITS
from gearpc_agent.tools import gateway as gateway_module
from gearpc_agent.tools.gateway import UNAVAILABLE, ToolGateway, ToolsUnavailableError


class FakeShopTools:
    """An MCP server of its own: the real one is a separate package the agent must not import."""

    def __init__(self) -> None:
        self.calls = 0
        self.connections = 0
        self.tokens: list[SecretStr | None] = []
        self.failing_connections = 0
        self.behaviour: Callable[[], Awaitable[None]] | None = None
        self.server = MCPServer("fake", log_level="ERROR")

        @self.server.tool()
        async def search_products(query: str) -> dict[str, list[dict[str, str | None]]]:
            """Search products."""
            self.calls += 1
            if self.behaviour:
                await self.behaviour()
            return {"products": [{"name": query, "brand": None}]}

        @self.server.tool()
        async def get_builds() -> dict[str, str]:
            return {}

        @self.server.tool()
        async def delete_everything() -> dict[str, str]:
            self.calls += 1
            return {}

    def connect(self, access_token: SecretStr | None) -> Client:
        self.connections += 1
        self.tokens.append(access_token)
        if self.connections <= self.failing_connections:
            raise ConnectionError("secret-host refused")
        return Client(self.server)


@pytest.fixture
def shop() -> FakeShopTools:
    return FakeShopTools()


@pytest.fixture
def gateway(shop: FakeShopTools) -> ToolGateway:
    return ToolGateway(shop.connect)


def test_only_allowed_tools_are_offered(
    shop: FakeShopTools, gateway: ToolGateway, caplog: pytest.LogCaptureFixture
) -> None:
    async def twice() -> list[str]:
        await gateway.definitions()
        return [tool.name for tool in await gateway.definitions()]

    assert asyncio.run(twice()) == ["search_products", "get_builds"]
    assert shop.connections == 1  # cached
    assert "lacks these tools: build_pc, change_build" in caplog.text


def test_definition_carries_what_the_model_needs(gateway: ToolGateway) -> None:
    tool = asyncio.run(gateway.definitions())[0]
    assert tool.description == "Search products."
    assert tool.parameters["required"] == ["query"]


def test_result_is_returned_as_data(gateway: ToolGateway) -> None:
    outcome = asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN))
    assert outcome.data == {"products": [{"name": "rtx", "brand": None}]}


def test_tool_that_is_not_allowed_never_reaches_the_server(shop: FakeShopTools, gateway: ToolGateway) -> None:
    outcome = asyncio.run(gateway.call("delete_everything", {}, TOKEN))
    assert (outcome.data, outcome.error) == (None, "There is no such tool.")
    assert shop.connections == 0


def test_tool_01_one_lost_connection_is_retried(shop: FakeShopTools, gateway: ToolGateway) -> None:
    shop.failing_connections = 1
    assert asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN)).data is not None
    assert shop.connections == 2


def test_tool_01_unreachable_server_is_reported(
    shop: FakeShopTools, gateway: ToolGateway, caplog: pytest.LogCaptureFixture
) -> None:
    shop.failing_connections = 99
    outcome = asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN))
    assert (outcome.data, outcome.error) == (None, UNAVAILABLE)
    assert shop.connections == DEFAULT_LIMITS.tool_attempts
    assert "secret-host" in caplog.text  # for us, not for the model

    with pytest.raises(ToolsUnavailableError):
        asyncio.run(gateway.definitions())


def test_tool_01_slow_tool_is_cut_off(shop: FakeShopTools) -> None:
    gateway = ToolGateway(shop.connect, DEFAULT_LIMITS.model_copy(update={"tool_timeout_seconds": 0.1}))

    async def hang() -> None:
        await asyncio.sleep(30)

    shop.behaviour = hang
    assert asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN)).error == UNAVAILABLE


def test_refusal_reaches_the_model_and_is_not_retried(shop: FakeShopTools, gateway: ToolGateway) -> None:
    async def refuse() -> None:
        raise ToolError("Brands it has: ASUS, MSI")

    shop.behaviour = refuse
    outcome = asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN))
    assert outcome.data is None
    assert "Brands it has: ASUS, MSI" in outcome.error
    assert shop.calls == 1


def test_wrong_arguments_are_explained_to_the_model(shop: FakeShopTools, gateway: ToolGateway) -> None:
    outcome = asyncio.run(gateway.call("search_products", {"text": "rtx"}, TOKEN))
    assert outcome.data is None
    assert "query" in outcome.error
    assert len(outcome.error) <= gateway_module.MAX_ERROR_CHARS
    assert shop.calls == 0


def test_cancelling_the_turn_stops_the_call(shop: FakeShopTools, gateway: ToolGateway) -> None:
    async def hang() -> None:
        await asyncio.sleep(30)

    shop.behaviour = hang

    async def scenario() -> None:
        async with asyncio.timeout(0.2):
            await gateway.call("search_products", {"query": "rtx"}, TOKEN)

    with pytest.raises(TimeoutError):
        asyncio.run(scenario())
    assert shop.calls == 1


def test_log_has_no_arguments(gateway: ToolGateway, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger=gateway_module.__name__):
        asyncio.run(gateway.call("search_products", {"query": "private words"}, TOKEN))
    assert "Tool search_products: ok" in caplog.text
    assert "private words" not in caplog.text


def test_after_a_failure_calls_fail_at_once_for_a_while(
    shop: FakeShopTools, gateway: ToolGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    shop.failing_connections = DEFAULT_LIMITS.tool_attempts
    assert asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN)).data is None
    assert asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN)).data is None
    assert shop.connections == DEFAULT_LIMITS.tool_attempts

    now = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: now + DEFAULT_LIMITS.tool_pause_seconds)
    assert asyncio.run(gateway.call("search_products", {"query": "rtx"}, TOKEN)).data is not None


def test_misspelt_argument_is_refused_instead_of_ignored(shop: FakeShopTools, gateway: ToolGateway) -> None:
    async def scenario() -> str:
        await gateway.definitions()
        return (await gateway.call("search_products", {"query": "rtx", "type": "gpu"}, TOKEN)).error

    assert asyncio.run(scenario()) == "Unknown arguments: type. Allowed: query."
    assert shop.calls == 0


def test_auth_only_calls_about_the_customer_carry_the_token(
    shop: FakeShopTools, gateway: ToolGateway
) -> None:
    async def calls() -> None:
        await gateway.definitions()
        await gateway.call("search_products", {"query": "rtx"}, TOKEN)
        await gateway.call("get_builds", {}, TOKEN)

    asyncio.run(calls())
    assert shop.tokens == [None, None, TOKEN]
