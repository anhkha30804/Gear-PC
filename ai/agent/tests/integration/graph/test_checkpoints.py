import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import psycopg
import pytest
from alembic.config import Config
from fakes import TOKEN, FakeTools, ScriptedModel, listed
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.graph.builder import AgentGraph, build_graph
from gearpc_agent.graph.state import TurnContext, new_turn
from gearpc_agent.tools.gateway import ToolOutcome


@pytest.fixture
def database_url(alembic_config: Config) -> str:
    return str(alembic_config.attributes["database_url"])


@asynccontextmanager
async def fresh_graph(database_url: str) -> AsyncIterator[AgentGraph]:
    """A new connection and graph each time, as after a restart."""
    async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
        await checkpointer.setup()
        yield build_graph(checkpointer)


def thread(conversation: str) -> RunnableConfig:
    return {"configurable": {"thread_id": conversation}}


async def answer(graph: AgentGraph, conversation: str, turn_id: str, text: str) -> None:
    prompt = build_prompt("rules", [CompletedTurn(1, "private history", "old answer")], "question")
    tools = FakeTools({"search_products": ToolOutcome({"products": [listed("private product")]})})
    model = ScriptedModel(replies=[[("search_products", {"query": "private question"})], text])
    async for _ in graph.astream(
        new_turn(turn_id),
        thread(conversation),
        context=TurnContext(model, tools, prompt, TOKEN),
        stream_mode="messages",
        durability="exit",
    ):
        pass


def run(steps: Any) -> Any:
    # psycopg's async mode needs this loop on Windows; see EVENT_LOOP in main.py.
    return asyncio.run(steps, loop_factory=asyncio.SelectorEventLoop)


EMPTY: dict[str, Any] = {
    "builds": [],
    "offers": [],
    "shown_offers": [],
    "active_build": None,
    "accessories": [],
    "requirements": {},
}


def test_persist_01_auth_02_state_survives_a_restart_per_conversation(database_url: str) -> None:
    async def steps() -> list[dict[str, Any]]:
        async with fresh_graph(database_url) as graph:
            await answer(graph, "a", "a-1", "first a")
            await answer(graph, "b", "b-1", "only b")
            await answer(graph, "a", "a-2", "second a")
        async with fresh_graph(database_url) as graph:
            return [(await graph.aget_state(thread(name))).values for name in ("a", "b", "c")]

    assert run(steps()) == [
        {"turn_id": "a-2", "answer": "second a", "products": [], **EMPTY},
        {"turn_id": "b-1", "answer": "only b", "products": [], **EMPTY},
        {},
    ]


def test_only_the_answer_is_kept_in_checkpoints(database_url: str) -> None:
    async def steps() -> None:
        async with fresh_graph(database_url) as graph:
            await answer(graph, "a", "a-1", "the answer")

    run(steps())
    with psycopg.connect(database_url) as db:
        saved = b"".join(
            bytes(row[0]) if isinstance(row[0], bytes | memoryview) else str(row[0]).encode()
            for query in (
                "SELECT checkpoint::text || metadata::text FROM checkpoints",
                "SELECT coalesce(blob, '') FROM checkpoint_blobs",
                "SELECT blob FROM checkpoint_writes",
            )
            for row in db.execute(query)
        )
    assert b"the answer" in saved
    assert b"private" not in saved
