"""An LLM and a shop under the test's control."""

import asyncio
import json
from collections.abc import AsyncIterator, Mapping
from typing import Any
from uuid import uuid4

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, BaseMessage, ToolCallChunk
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_core.runnables import Runnable
from pydantic import Field

from gearpc_agent.tools.gateway import ToolDefinition, ToolGateway, ToolOutcome, ToolsUnavailableError

# Text to say, calls to make as (tool, arguments), or an exception to raise.
type Reply = str | list[tuple[str, dict[str, Any]]] | Exception


class ScriptedModel(BaseChatModel):
    """Gives one reply per call, text word by word."""

    replies: list[Any]
    # When set, every call waits for it before answering.
    gate: asyncio.Event | None = None
    calls: list[list[BaseMessage]] = Field(default_factory=list)
    # What came with each call.
    tool_choices: list[str | None] = Field(default_factory=list)
    tools_offered: list[list[str]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, *, tool_choice: str | None = None, **kwargs: Any) -> Runnable[Any, Any]:
        return self.bind(tools=tools, tool_choice=tool_choice)

    def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
        raise NotImplementedError("the agent always streams")

    async def _astream(
        self, messages: list[BaseMessage], *args: Any, **kwargs: Any
    ) -> AsyncIterator[ChatGenerationChunk]:
        self.calls.append(messages)
        self.tool_choices.append(kwargs.get("tool_choice"))
        self.tools_offered.append([tool["name"] for tool in kwargs.get("tools", [])])
        if self.gate:
            await self.gate.wait()
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, list):
            chunks = [
                ToolCallChunk(
                    name=name, args=json.dumps(arguments), id=f"{len(self.calls)}-{index}", index=index
                )
                for index, (name, arguments) in enumerate(reply)
            ]
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=chunks))
            return
        for word in reply.split(" "):
            yield ChatGenerationChunk(message=AIMessageChunk(content=word + " "))


def listed(name: str, **changes: Any) -> dict[str, Any]:
    """A product as the MCP server returns it."""
    return {
        "id": str(uuid4()),
        "name": name,
        "slug": name.lower().replace(" ", "-"),
        "image_url": "http://media/image.png",
        "price_from": 14_990_000,
        "price_to": 14_990_000,
        "in_stock": True,
        **changes,
    }


class FakeTools(ToolGateway):
    """Answers each tool with a fixed outcome. Without outcomes the shop counts as unreachable."""

    def __init__(self, outcomes: Mapping[str, ToolOutcome] | None = None) -> None:
        super().__init__(_no_connection)
        self._outcomes = outcomes or {}
        self.received: list[tuple[str, dict[str, Any]]] = []

    async def definitions(self) -> list[ToolDefinition]:
        if not self._outcomes:
            raise ToolsUnavailableError
        return [ToolDefinition(name, "", {"type": "object"}) for name in self._outcomes]

    async def call(self, name: str, arguments: dict[str, Any]) -> ToolOutcome:
        self.received.append((name, arguments))
        return self._outcomes[name]


def _no_connection() -> Any:
    raise AssertionError("tests must not connect to an MCP server")
