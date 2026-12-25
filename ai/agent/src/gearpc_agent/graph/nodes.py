"""The steps of the graph: ask the model, run the tools it wants, ask again, until it answers."""

import asyncio
import logging
import re
from dataclasses import replace
from typing import Any, Literal

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolCall, ToolMessage
from langgraph.runtime import Runtime

from gearpc_agent.context import builds as build_context
from gearpc_agent.context.builds import ActiveBuild, BuildCard
from gearpc_agent.context.products import UnknownCodeError, schema_with_codes
from gearpc_agent.context.prompt import Prompt
from gearpc_agent.context.requirements import InvalidPatchError, Requirements, apply, describe
from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.graph.state import AgentState, TurnContext, TurnWork
from gearpc_agent.tools import builds as build_tools
from gearpc_agent.tools.compact import compact
from gearpc_agent.tools.gateway import ToolDefinition, ToolGateway, ToolOutcome, ToolsUnavailableError
from gearpc_agent.tools.requirements import NEEDS, NO_USE_NAMED, UPDATE_REQUIREMENTS, names_no_use

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 6
MAX_CALLS_PER_ROUND = 4
# Rounds in which every call failed: one is a chance to correct the arguments, two is a dead end.
MAX_FAILED_ROUNDS = 2
# Starting value from the design document, section 9. Checked between rounds, so the last one may exceed it.
MAX_TOOL_TOKENS = 6_000
LOOK_UP_PRICES = (
    "This contains no prices. Before you state a price or a total, get it with get_products, or for a whole"
    " PC with the build tools."
)
BUILD_AGAIN = (
    "The build under discussion does not follow this yet. Unless you just called build_pc, call it now; do"
    " not judge yourself whether the old build still suits."
)
ANSWER_NOW = (
    "(Not from the customer.) Answer the customer now, in their language, with what you have found so far,"
    " and say what you could not find or do."
)


# The system prompt asks for the customer's language, but Vietnamese store data comes after it, and the LLM
# then answered English in Vietnamese. Said at the end of the system prompt and again
# after the data, this order is mostly followed.
IN_ENGLISH = (
    "(Not from the customer.) The customer writes English: write the whole answer in English, and translate"
    " the store's Vietnamese notes and 'bộ 1' (build 1). Only product names stay as they are."
)
# None of these is a Vietnamese word typed without accents, except "the"; hence two of them.
_ENGLISH = "the what which want need with for have is are this that please how much does your you under"
ENGLISH_WORDS = frozenset(_ENGLISH.split())
MIN_ENGLISH_WORDS = 2


class EmptyAnswerError(Exception):
    """The model returned no text, for example because its safety filter stopped it."""


async def prepare(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    prompt = runtime.context.prompt
    requirements = Requirements.model_validate(state.get("requirements", {}))
    saved = state.get("active_build")
    active = ActiveBuild.model_validate(saved) if saved else None
    return {"work": TurnWork(_to_messages(prompt), prompt.products, requirements, active)}


async def ask_model(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work, model = state["work"], runtime.context.model
    # Out of budget, the tools stay declared, as the messages refer to them, but may no longer be called.
    bound = model.bind_tools(
        [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": schema_with_codes(tool.parameters),
            }
            for tool in (UPDATE_REQUIREMENTS, *await _shop_tools(runtime.context.tools))
        ],
        tool_choice="auto" if _may_use_tools(work) else "none",
    )
    messages = _to_send(work)
    reply = await bound.ainvoke(messages)
    if not reply.text.strip() and not (reply.tool_calls and _may_use_tools(work)):
        # Seen with Gemini: it asks for one more tool although it may not. Nothing was streamed yet.
        logger.warning("No answer in the reply of the model; asking once more")
        reply = await bound.ainvoke([*messages, HumanMessage(ANSWER_NOW)])
    return {"work": replace(work, messages=(*work.messages, reply))}


def after_model(state: AgentState) -> Literal["run_tools", "finish"]:
    return "run_tools" if _requested_calls(state["work"]) and _may_use_tools(state["work"]) else "finish"


async def run_tools(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work = state["work"]
    calls = _requested_calls(work)
    to_run = calls[:MAX_CALLS_PER_ROUND]
    texts = [""] * len(to_run)
    failed = 0

    # What the customer wants comes first: a build asked for in the same step must already respect it.
    requirements = work.requirements
    for index, call in enumerate(to_run):
        if call["name"] == UPDATE_REQUIREMENTS.name:
            try:
                wanted = call["args"]
                guessed = _guesses_the_use(work, requirements, wanted)
                if guessed:
                    wanted = {name: value for name, value in wanted.items() if name not in NEEDS}
                requirements = apply(requirements, wanted, work.products)
                known = describe(requirements, work.products) or "nothing"
                texts[index] = f"Recorded. Now:\n{known}\n{LOOK_UP_PRICES}"
                if work.active_build and build_tools.is_outdated_by(work.requirements, requirements):
                    texts[index] += f"\n{BUILD_AGAIN}"
                if guessed:
                    texts[index] += f"\n{NO_USE_NAMED}"
            except InvalidPatchError as exc:
                failed += 1
                texts[index] = str(exc)
    work = replace(work, requirements=requirements)

    shop_calls = [
        (index, call) for index, call in enumerate(to_run) if call["name"] != UPDATE_REQUIREMENTS.name
    ]
    if shop_calls:
        runtime.stream_writer("searching")
    outcomes = await asyncio.gather(
        *(_call(runtime.context, call, work, state["turn_id"]) for _, call in shop_calls)
    )
    for (index, call), outcome in zip(shop_calls, outcomes, strict=True):
        if outcome.data is None:
            failed += 1
            texts[index] = outcome.error
        else:
            work, texts[index] = _take_in(work, call["name"], outcome.data)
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
    work = state["work"]
    products, requirements = work.products, work.requirements
    answer = products.without_codes(answer)
    cards = products.named_in(answer)
    return {
        "answer": answer,
        "products": [card.model_dump(mode="json") for card in cards],
        "builds": [build.model_dump(mode="json") for build in work.builds],
        "active_build": work.active_build.model_dump(mode="json") if work.active_build else None,
        "requirements": requirements.model_dump(mode="json", exclude_defaults=True),
    }


async def _call(context: TurnContext, call: ToolCall, work: TurnWork, turn_id: str) -> ToolOutcome:
    try:
        arguments = work.products.with_ids(call["args"])
        arguments = build_tools.fill_in(
            call["name"], arguments, work.requirements, work.active_build, turn_id
        )
    except UnknownCodeError as exc:
        return ToolOutcome(
            None, f"There is no product code {exc}. Use a code you were given, or search first."
        )
    except build_tools.MissingInformationError as exc:
        return ToolOutcome(None, str(exc))
    return await context.tools.call(call["name"], arguments, context.access_token)


def _take_in(work: TurnWork, tool: str, data: dict[str, Any]) -> tuple[TurnWork, str]:
    """Remembers what a tool returned, and says it to the model."""
    if tool not in build_tools.ABOUT_A_BUILD:
        if "verdict" in data:
            data = {"fit": build_context.fit_in_words(data["verdict"], data["checks"]), **data}
            del data["verdict"]
        products, shown = work.products.with_codes(data)
        return replace(work, products=products), compact(shown)

    cards = tuple(BuildCard.model_validate(build) for build in data["builds"])
    if tool == build_tools.BUILD_PC:
        data = {**data, "not_taken_into_account": build_tools.not_used(work.requirements)}
    products, shown = build_context.for_model(data, cards, work.products)
    work = replace(work, products=products, builds=cards or work.builds)
    if cards and tool in build_tools.ACTIVATING:
        work = replace(work, active_build=build_context.activate(cards[0]))
    return work, compact(shown)


def _to_send(work: TurnWork) -> list[BaseMessage]:
    system, *others = work.messages
    asked = next((m.text for m in reversed(others) if isinstance(m, HumanMessage)), "")
    if not _is_english(asked):
        return list(work.messages)
    after_data = [HumanMessage(IN_ENGLISH)] if isinstance(others[-1], ToolMessage) else []
    return [SystemMessage(f"{system.text}\n\n{IN_ENGLISH}"), *others, *after_data]


def _is_english(text: str) -> bool:
    return len(ENGLISH_WORDS.intersection(re.findall(r"\w+", text.lower()))) >= MIN_ENGLISH_WORDS


def _guesses_the_use(work: TurnWork, known: Requirements, wanted: dict[str, Any]) -> bool:
    """Told only a budget, the LLM recorded office work one time in four, whatever the instructions said."""
    if known.main_needs or known.secondary_needs or not any(wanted.get(name) for name in NEEDS):
        return False
    return names_no_use(message.text for message in work.messages if isinstance(message, HumanMessage))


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
        return [build_tools.for_model(tool) for tool in await tools.definitions()]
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
