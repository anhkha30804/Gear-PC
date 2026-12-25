import asyncio
from typing import Any

import pytest
from fakes import FakeTools, Reply, ScriptedModel, listed
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver

from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.graph import nodes
from gearpc_agent.graph.builder import AgentGraph, build_graph
from gearpc_agent.graph.nodes import EmptyAnswerError
from gearpc_agent.graph.state import TurnContext, new_turn
from gearpc_agent.prompts import system_prompt
from gearpc_agent.tools.gateway import ToolOutcome

CONFIG: RunnableConfig = {"configurable": {"thread_id": "conversation-1"}}
RTX = listed("RTX 5060")
FOUND = ToolOutcome({"products": [RTX]})
REFUSED = ToolOutcome(None, "no such brand")
SEARCH: Reply = [("search_products", {"query": "rtx"})]


async def answer(
    model: ScriptedModel, tools: FakeTools, graph: AgentGraph | None = None
) -> tuple[str | None, list[str]]:
    """The answer and the pieces of text streamed on the way."""
    pieces = []
    final: dict[str, Any] = {}
    prompt = build_prompt("rules", [CompletedTurn(1, "before", "earlier answer")], "now")
    async for _, payload in (graph or build_graph(InMemorySaver())).astream(
        new_turn("turn-2"),
        CONFIG,
        context=TurnContext(model, tools, prompt),
        stream_mode=["messages", "values"],
    ):
        if isinstance(payload, dict):
            final = payload
        elif isinstance(payload[0], AIMessageChunk) and payload[0].text:
            pieces.append(str(payload[0].text))
    return final["answer"], pieces


def shop(outcome: ToolOutcome = FOUND) -> FakeTools:
    return FakeTools({"search_products": outcome, "get_products": outcome})


def test_answer_without_tools_is_streamed() -> None:
    model = ScriptedModel(replies=["one two three"])
    text, pieces = asyncio.run(answer(model, shop()))
    assert text == "one two three"
    assert pieces == ["one ", "two ", "three "]
    assert model.calls == [
        [SystemMessage("rules"), HumanMessage("before"), AIMessage("earlier answer"), HumanMessage("now")]
    ]
    assert model.tool_choices == ["auto"]


def test_tool_results_go_back_to_the_model() -> None:
    model = ScriptedModel(replies=[SEARCH, "we have it"])
    tools = shop()
    assert asyncio.run(answer(model, tools))[0] == "we have it"

    assert tools.received == [("search_products", {"query": "rtx"})]
    question, request, result = model.calls[1][-3:]
    assert question == HumanMessage("now")
    assert isinstance(request, AIMessage) and isinstance(result, ToolMessage)
    assert (result.tool_call_id, result.text) == (request.tool_calls[0]["id"], result.text)
    assert '"code":"p1"' in result.text and "RTX 5060" in result.text
    assert RTX["id"] not in result.text


def test_ctx_05_every_call_gets_exactly_one_result() -> None:
    model = ScriptedModel(replies=[[("search_products", {"query": str(no)}) for no in range(6)], "done"])
    tools = shop()
    asyncio.run(answer(model, tools))

    request = next(
        message for message in model.calls[1] if isinstance(message, AIMessage) and message.tool_calls
    )
    results = [message for message in model.calls[1] if isinstance(message, ToolMessage)]
    assert [result.tool_call_id for result in results] == [call["id"] for call in request.tool_calls]
    assert len(tools.received) == nodes.MAX_CALLS_PER_ROUND
    assert [result.text.startswith("Not run") for result in results] == [False] * 4 + [True] * 2


def test_tool_rounds_are_limited() -> None:
    model = ScriptedModel(replies=[SEARCH] * nodes.MAX_TOOL_ROUNDS + ["enough"])
    tools = shop()
    assert asyncio.run(answer(model, tools))[0] == "enough"
    assert len(tools.received) == nodes.MAX_TOOL_ROUNDS
    assert model.tool_choices == ["auto"] * nodes.MAX_TOOL_ROUNDS + ["none"]


def test_a_model_that_ignores_the_limit_gets_no_more_tools() -> None:
    tools = shop()
    with pytest.raises(EmptyAnswerError):
        asyncio.run(answer(ScriptedModel(replies=[SEARCH] * 20), tools))
    assert len(tools.received) == nodes.MAX_TOOL_ROUNDS


def test_repeated_failures_end_the_search_early() -> None:
    model = ScriptedModel(replies=[SEARCH, SEARCH, "cannot check"])
    assert asyncio.run(answer(model, shop(REFUSED)))[0] == "cannot check"
    assert model.tool_choices == ["auto", "auto", "none"]


def test_large_results_end_the_search_early() -> None:
    large = ToolOutcome({"text": "x" * nodes.MAX_TOOL_TOKENS * 3})
    model = ScriptedModel(replies=[SEARCH, "that is plenty"])
    assert asyncio.run(answer(model, shop(large)))[0] == "that is plenty"
    assert model.tool_choices == ["auto", "none"]


def test_unreachable_shop_still_gets_an_answer() -> None:
    model = ScriptedModel(replies=["cannot check right now"])
    assert asyncio.run(answer(model, FakeTools()))[0] == "cannot check right now"
    assert model.tool_choices == ["auto"]
    assert model.tools_offered == [["update_requirements"]]


def test_empty_answer_fails_and_does_not_look_answered() -> None:
    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=["first"]), shop(), graph)
        with pytest.raises(EmptyAnswerError):
            await answer(ScriptedModel(replies=[SEARCH, " "]), shop(), graph)
        return (await graph.aget_state(CONFIG)).values

    # The unfinished work is not kept either.
    assert asyncio.run(run()) == {"turn_id": "turn-2", "answer": None, "products": [], "requirements": {}}


def test_system_prompt_is_packaged() -> None:
    assert "GearPC" in system_prompt()


def test_code_is_turned_back_into_the_id() -> None:
    details: Reply = [("get_products", {"product_ids": ["p1"]})]
    tools = shop()
    asyncio.run(answer(ScriptedModel(replies=[SEARCH, details, "done"]), tools))
    assert tools.received[1] == ("get_products", {"product_ids": [RTX["id"]]})


def test_made_up_code_never_reaches_the_shop() -> None:
    model = ScriptedModel(replies=[[("get_products", {"product_ids": ["p7"]})], "sorry"])
    tools = shop()
    asyncio.run(answer(model, tools))
    assert tools.received == []
    assert "no product code p7" in model.calls[1][-1].text


def test_code_written_by_the_model_is_not_in_the_answer() -> None:
    text, _ = asyncio.run(answer(ScriptedModel(replies=[SEARCH, "RTX 5060 (p1) fits"]), shop()))
    assert text == "RTX 5060 fits"


def test_requirements_are_recorded_beside_a_search() -> None:
    both: Reply = [("update_requirements", {"budget": 16_000_000}), ("search_products", {"query": "rtx"})]
    choose: Reply = [("update_requirements", {"choose_parts": ["p1"]})]
    model, tools = ScriptedModel(replies=[both, choose, "done"]), shop()

    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await answer(model, tools, graph)
        return dict((await graph.aget_state(CONFIG)).values["requirements"])

    assert asyncio.run(run()) == {
        "budget": 16_000_000,
        "parts": [{"id": RTX["id"], "name": "RTX 5060"}],
    }
    assert tools.received == [("search_products", {"query": "rtx"})]
    first, second = model.calls[1][-2:]
    assert "at most 16000000 VND" in first.text and '"code":"p1"' in second.text


def test_failed_turn_leaves_the_requirements_as_they_were() -> None:
    def budget(amount: int) -> Reply:
        return [("update_requirements", {"budget": amount})]

    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=[budget(20_000_000), "ok"]), shop(), graph)
        with pytest.raises(EmptyAnswerError):
            await answer(ScriptedModel(replies=[budget(5_000_000), " "]), shop(), graph)
        return dict((await graph.aget_state(CONFIG)).values["requirements"])

    assert asyncio.run(run()) == {"budget": 20_000_000}
