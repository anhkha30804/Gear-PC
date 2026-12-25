"""The steps of the graph."""

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from gearpc_agent.context.prompt import Prompt
from gearpc_agent.graph.state import AgentState, TurnContext


class EmptyAnswerError(Exception):
    """The model returned no text, for example because its safety filter stopped it."""


async def respond(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    reply = await runtime.context.model.ainvoke(_to_messages(runtime.context.prompt))
    answer = reply.text.strip()
    if not answer:
        raise EmptyAnswerError(f"finish reason: {reply.response_metadata.get('finish_reason')}")
    return {"answer": answer}


def _to_messages(prompt: Prompt) -> list[BaseMessage]:
    messages: list[BaseMessage] = [SystemMessage(prompt.system)]
    for message in prompt.messages:
        messages.append(
            HumanMessage(message.content) if message.role == "user" else AIMessage(message.content)
        )
    return messages
