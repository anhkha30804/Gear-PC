import asyncio
from typing import Any

import pytest
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import Field

from gearpc_agent.context.prompt import Message, Prompt, build_prompt
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.graph.builder import build_graph
from gearpc_agent.graph.nodes import EmptyAnswerError
from gearpc_agent.graph.state import TurnContext
from gearpc_agent.prompts import system_prompt

CONFIG: RunnableConfig = {"configurable": {"thread_id": "conversation-1"}}
PROMPT = Prompt("rules", [Message("user", "now")], history_turns=0, estimated_tokens=0)


class RecordingModel(GenericFakeChatModel):
    received: list[list[BaseMessage]] = Field(default_factory=list)

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> Any:
        self.received.append(messages)
        return super()._generate(messages, *args, **kwargs)


def fake_model(*answers: str) -> RecordingModel:
    return RecordingModel(messages=iter([AIMessage(answer) for answer in answers]))


def test_model_receives_the_whole_prompt_in_order() -> None:
    model = fake_model("  hello  ")
    prompt = build_prompt("rules", [CompletedTurn(1, "before", "answer")], "now")

    result = asyncio.run(
        build_graph(InMemorySaver()).ainvoke(
            {"turn_id": "turn-2", "answer": None}, CONFIG, context=TurnContext(model, prompt)
        )
    )

    assert model.received == [
        [SystemMessage("rules"), HumanMessage("before"), AIMessage("answer"), HumanMessage("now")]
    ]
    assert result == {"turn_id": "turn-2", "answer": "hello"}


def test_answer_can_be_streamed() -> None:
    async def stream() -> list[str]:
        graph = build_graph(InMemorySaver())
        context = TurnContext(fake_model("one two three"), PROMPT)
        return [
            chunk.text
            async for chunk, _ in graph.astream(
                {"turn_id": "turn-1", "answer": None}, CONFIG, context=context, stream_mode="messages"
            )
            if isinstance(chunk, AIMessageChunk)
        ]

    pieces = asyncio.run(stream())
    assert len(pieces) > 1
    assert "".join(pieces) == "one two three"


def test_empty_answer_fails_and_does_not_look_answered() -> None:
    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await graph.ainvoke(
            {"turn_id": "turn-1", "answer": None}, CONFIG, context=TurnContext(fake_model("first"), PROMPT)
        )
        with pytest.raises(EmptyAnswerError):
            await graph.ainvoke(
                {"turn_id": "turn-2", "answer": None}, CONFIG, context=TurnContext(fake_model(" "), PROMPT)
            )
        return (await graph.aget_state(CONFIG)).values

    assert asyncio.run(run()) == {"turn_id": "turn-2", "answer": None}


def test_system_prompt_is_packaged() -> None:
    assert "GearPC" in system_prompt()
