"""The steps of the graph: ask the model, run the tools it wants, ask again, until it answers."""

import asyncio
from dataclasses import replace
from typing import Any, Literal

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolCall, ToolMessage
from langgraph.runtime import Runtime

from gearpc_agent.context.products import ProductBook, UnknownCodeError, schema_with_codes
from gearpc_agent.context.prompt import Prompt
from gearpc_agent.context.requirements import InvalidPatchError, Requirements, apply, describe
from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.graph.state import AgentState, TurnContext, TurnWork
from gearpc_agent.tools.compact import compact
from gearpc_agent.tools.gateway import ToolDefinition, ToolGateway, ToolOutcome, ToolsUnavailableError
from gearpc_agent.tools.requirements import UPDATE_REQUIREMENTS

MAX_TOOL_ROUNDS = 6
MAX_CALLS_PER_ROUND = 4
# Rounds in which every call failed: one is a chance to correct the arguments, two is a dead end.
MAX_FAILED_ROUNDS = 2
# Starting value from the design document, section 9. Checked between rounds, so the last one may exceed it.
MAX_TOOL_TOKENS = 6_000
LOOK_UP_PRICES = "This contains no prices. Before you state a price or a total, get it with get_products."


class EmptyAnswerError(Exception):
    """The model returned no text, for example because its safety filter stopped it."""


async def prepare(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    prompt = runtime.context.prompt
    requirements = Requirements.model_validate(state.get("requirements", {}))
    return {"work": TurnWork(_to_messages(prompt), prompt.products, requirements)}


async def ask_model(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work, model = state["work"], runtime.context.model
    # Out of budget, the tools stay declared, as the messages refer to them, but may no longer be called.
    reply = await model.bind_tools(
        [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": schema_with_codes(tool.parameters),
            }
            for tool in (UPDATE_REQUIREMENTS, *await _shop_tools(runtime.context.tools))
        ],
        tool_choice="auto" if _may_use_tools(work) else "none",
    ).ainvoke(work.messages)
    return {"work": replace(work, messages=(*work.messages, reply))}


def after_model(state: AgentState) -> Literal["run_tools", "finish"]:
    return "run_tools" if _requested_calls(state["work"]) and _may_use_tools(state["work"]) else "finish"


async def run_tools(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work = state["work"]
    calls = _requested_calls(work)
    to_run = calls[:MAX_CALLS_PER_ROUND]
    shop_calls = [call for call in to_run if call["name"] != UPDATE_REQUIREMENTS.name]
    if shop_calls:
        runtime.stream_writer("searching")
    outcomes = await asyncio.gather(
        *(_call(runtime.context.tools, call, work.products) for call in shop_calls)
    )
    outcome_of = iter(outcomes)
    products, requirements = work.products, work.requirements
    texts, failed = [], 0
    for call in to_run:
        if call["name"] == UPDATE_REQUIREMENTS.name:
            try:
                requirements = apply(requirements, call["args"], products)
                texts.append(
                    f"Recorded. Now:\n{describe(requirements, products) or 'nothing'}\n{LOOK_UP_PRICES}"
                )
            except InvalidPatchError as exc:
                failed += 1
                texts.append(str(exc))
        elif (outcome := next(outcome_of)).data is None:
            failed += 1
            texts.append(outcome.error)
        else:
            products, shown = products.with_codes(outcome.data)
            texts.append(compact(shown))
    # Every call needs its answer, or the provider rejects the conversation.
    texts += [f"Not run: at most {MAX_CALLS_PER_ROUND} calls at once."] * (len(calls) - len(to_run))
    results = [
        ToolMessage(text, tool_call_id=call["id"], name=call["name"])
        for call, text in zip(calls, texts, strict=True)
    ]
    return {
        "work": replace(
            work,
            messages=(*work.messages, *results),
            products=products,
            requirements=requirements,
            tool_rounds=work.tool_rounds + 1,
            failed_rounds=work.failed_rounds + (failed == len(to_run)),
            tool_tokens=work.tool_tokens + sum(estimate_tokens(text) for text in texts),
        )
    }


async def finish(state: AgentState) -> dict[str, Any]:
    reply = state["work"].messages[-1]
    answer = reply.text.strip()
    if not answer:
        raise EmptyAnswerError(f"finish reason: {reply.response_metadata.get('finish_reason')}")
    products, requirements = state["work"].products, state["work"].requirements
    answer = products.without_codes(answer)
    cards = products.named_in(answer)
    return {
        "answer": answer,
        "products": [card.model_dump(mode="json") for card in cards],
        "requirements": requirements.model_dump(mode="json", exclude_defaults=True),
    }


async def _call(tools: ToolGateway, call: ToolCall, products: ProductBook) -> ToolOutcome:
    try:
        arguments = products.with_ids(call["args"])
    except UnknownCodeError as exc:
        return ToolOutcome(
            None, f"There is no product code {exc}. Use a code you were given, or search first."
        )
    return await tools.call(call["name"], arguments)


def _may_use_tools(work: TurnWork) -> bool:
    return (
        work.tool_rounds < MAX_TOOL_ROUNDS
        and work.failed_rounds < MAX_FAILED_ROUNDS
        and work.tool_tokens < MAX_TOOL_TOKENS
    )


def _requested_calls(work: TurnWork) -> list[ToolCall]:
    reply = work.messages[-1]
    return reply.tool_calls if isinstance(reply, AIMessage) else []


async def _shop_tools(tools: ToolGateway) -> list[ToolDefinition]:
    try:
        return await tools.definitions()
    except ToolsUnavailableError:
        # The system prompt tells the model what to say when it has no tools.
        return []


def _to_messages(prompt: Prompt) -> tuple[BaseMessage, ...]:
    return (
        SystemMessage(prompt.system),
        *(
            HumanMessage(message.content) if message.role == "user" else AIMessage(message.content)
            for message in prompt.messages
        ),
    )
