"""The steps of the graph: ask the model, run the tools it wants, ask again, until it answers."""

import asyncio
import logging
import re
from dataclasses import replace
from typing import Any, Literal
from uuid import UUID

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolCall, ToolMessage
from langgraph.runtime import Runtime

from gearpc_agent.context import builds as build_context
from gearpc_agent.context import notes
from gearpc_agent.context.answer_check import Result, check, without
from gearpc_agent.context.builds import ActiveBuild, BuildCard, vnd
from gearpc_agent.context.cart import cart_for_model
from gearpc_agent.context.evidence import Evidence, add_products, collect
from gearpc_agent.context.offers import (
    ADD_TO_CART,
    NO_CARD,
    CannotOfferError,
    Offer,
    offer_for_model,
    same_as_before,
)
from gearpc_agent.context.products import UnknownCodeError, schema_with_codes
from gearpc_agent.context.prompt import Prompt
from gearpc_agent.context.requirements import InvalidPatchError, Requirements, apply, describe
from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.graph.state import AgentState, TurnContext, TurnWork
from gearpc_agent.limits import Limits
from gearpc_agent.tools import builds as build_tools
from gearpc_agent.tools import offers as offer_tool
from gearpc_agent.tools.compact import compact
from gearpc_agent.tools.gateway import (
    GET_CART,
    ToolDefinition,
    ToolGateway,
    ToolOutcome,
    ToolsUnavailableError,
)
from gearpc_agent.tools.offers import OFFER_ACTION
from gearpc_agent.tools.requirements import (
    NEEDS,
    NO_USE_NAMED,
    ONE_PART_WANTED,
    UPDATE_REQUIREMENTS,
    asks_only_for_a_part,
    names_no_use,
)

logger = logging.getLogger(__name__)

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


# Told that no card was shown, the LLM still pointed to its button in every second answer to "is it saved?".
_BUTTON = re.compile(r"(bấm|nhấn|press|click)[^.\n]{0,30} (nút|button)", re.IGNORECASE)
NO_BUTTON = (
    "(Not from the customer.) Your answer mentions a button, but the customer sees none. Call offer_action to"
    " show it, or answer again without mentioning a button."
)
TWO_CARDS = "that there are two cards, one for the PC and one for the accessories, each with its own button"
# Put in front of what the code itself tells the LLM in the customer's place.
NOT_THE_CUSTOMER = "(Not from the customer.)"
GET_PRODUCTS = "get_products"
# They return builds without the accessories picked earlier from the same budget.
WITH_ACCESSORIES = frozenset({build_tools.GET_BUILDS, build_tools.CHOOSE_BUILD, build_tools.CHANGE_BUILD})
MAX_LOOKED_UP = 8
CORRECT_THIS = (
    f"{NOT_THE_CUSTOMER} Your answer states things that no tool returned in this message:\n%s\n"
    "Look them up if you can, or leave them out; do not guess. Then write the whole answer again for the"
    " customer, in their language, without mentioning this correction."
)
_WHY = {
    "price": "this amount is in no tool result",
    "wrong_price": "this is the price of another product or build",
    "spec": "the shop's data on this product does not say so",
    "stock": "the shop's stock or warranty data does not say so",
    "benchmark": "the shop has no performance measurements",
    "fit": "the check did not confirm that all parts fit; say what is not confirmed",
    "done": "nothing shows that this was done",
    "promotion": "the shop returned no promotion or gift",
}
NOTHING_LEFT = {
    True: "Mình chưa xác nhận được thông tin này. Bạn xem giá và tình trạng trên thẻ bên dưới nhé.",
    False: "Mình chưa xác nhận được thông tin này với dữ liệu của shop. Bạn hỏi cụ thể hơn giúp mình nhé.",
}
NOTHING_LEFT_ENGLISH = {
    True: "I could not confirm this. Please see the price and stock on the cards below.",
    False: "I could not confirm this with the store's data. Please ask again with more detail.",
}


class EmptyAnswerError(Exception):
    """The model returned no text, for example because its safety filter stopped it."""


async def prepare(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    prompt = runtime.context.prompt
    requirements = Requirements.model_validate(state.get("requirements", {}))
    saved = state.get("active_build")
    active = ActiveBuild.model_validate(saved) if saved else None
    shown = tuple(Offer.model_validate(offer) for offer in state.get("shown_offers", []))
    accessories = tuple(UUID(id_) for id_ in state.get("accessories", []))
    work = TurnWork(
        _to_messages(prompt),
        prompt.products,
        requirements,
        active,
        accessories=accessories,
        shown_offers=shown,
    )
    return {"work": work}


async def ask_model(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work = state["work"]
    if work.sent_back is None:
        reply: BaseMessage = await _ask(work, runtime)
    else:
        # The customer already has an answer that is mostly right: a correction that fails must not lose it.
        try:
            async with asyncio.timeout(runtime.context.limits.correction_timeout_seconds):
                reply = await _ask(work, runtime)
        except Exception as exc:
            logger.warning("Turn %s was not corrected: %s", state["turn_id"], type(exc).__name__)
            reply = AIMessage("")
    return {"work": replace(work, messages=(*work.messages, reply))}


async def _ask(work: TurnWork, runtime: Runtime[TurnContext]) -> BaseMessage:
    model, limits = runtime.context.model, runtime.context.limits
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
        tool_choice="auto" if _may_use_tools(work, limits) else "none",
    )
    messages = _to_send(work)
    reply = await bound.ainvoke(messages)
    if not reply.text.strip() and not (reply.tool_calls and _may_use_tools(work, limits)):
        # Seen with Gemini: it asks for one more tool although it may not. Nothing was streamed yet.
        logger.warning("No answer in the reply of the model; asking once more")
        reply = await bound.ainvoke([*messages, HumanMessage(ANSWER_NOW)])
    elif not reply.tool_calls and _BUTTON.search(reply.text) and not (work.offers or work.shown_offers):
        logger.warning("The answer points to a button that is not there; asking once more")
        runtime.stream_writer("searching")  # the client drops the text shown so far
        reply = await bound.ainvoke([*messages, AIMessage(reply.text), HumanMessage(NO_BUTTON)])
    return reply


def after_model(state: AgentState, runtime: Runtime[TurnContext]) -> Literal["run_tools", "check_answer"]:
    work = state["work"]
    may_use_tools = _may_use_tools(work, runtime.context.limits)
    return "run_tools" if _requested_calls(work) and may_use_tools else "check_answer"


async def check_answer(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    """Compares the answer with what the tools returned. The LLM gets one chance to correct it; after that,
    what has no evidence is left out."""
    work = state["work"]
    answer = work.products.without_codes(work.messages[-1].text.strip())
    if not answer:
        if work.sent_back is None:
            return {}  # finish reports it
        answer = work.sent_back  # no correction came: use what was right in the first one
    work, result = await _find_problems(runtime.context, work, answer)
    problems = result.problems
    if result.noted:
        logger.info("Turn %s said, not checked: %s", state["turn_id"], dict(result.noted))
    if not problems:
        return {"work": work}
    # The codes and the numbers only: what else was said stays out of the log.
    found = ", ".join(f"{problem.code} {problem.said!r}" for problem in problems)
    if runtime.context.evidence_mode == "log":
        logger.warning("Turn %s would be corrected: %s", state["turn_id"], found)
        return {"work": work}
    logger.warning(
        "Turn %s stated without evidence (%s): %s",
        state["turn_id"],
        "2nd" if work.sent_back else "1st",
        found,
    )
    if work.sent_back is None:
        runtime.stream_writer("searching")  # the client drops the text shown so far
        wrong = "\n".join(dict.fromkeys(f'- "{problem.said}": {_WHY[problem.code]}' for problem in problems))
        return {
            "work": replace(
                work,
                # Without the calls it may have asked for on top: they get no answer.
                messages=(*work.messages[:-1], AIMessage(answer), HumanMessage(CORRECT_THIS % wrong)),
                sent_back=answer,
            )
        }
    left = without(answer, problems)
    if not left:
        texts = NOTHING_LEFT_ENGLISH if _is_english(_asked(work)) else NOTHING_LEFT
        left = texts[bool(work.products.named_in(answer) or work.builds or work.offers)]
    return {"work": replace(work, verified_answer=left)}


def after_check(state: AgentState) -> Literal["ask_model", "finish"]:
    # The correction just asked for is the last message; the reply to it is checked again.
    return "ask_model" if isinstance(state["work"].messages[-1], HumanMessage) else "finish"


async def _find_problems(context: TurnContext, work: TurnWork, answer: str) -> tuple[TurnWork, Result]:
    evidence = _evidence(work)
    result = check(answer, evidence)
    if result.problems and result.unread:
        # The LLM may be right without having read it now: ask the shop before asking the LLM.
        ids = [str(id_) for id_, name in work.products.names.items() if name in result.unread][:MAX_LOOKED_UP]
        found = (
            await context.tools.call(GET_PRODUCTS, {"product_ids": ids}, context.access_token)
            if ids
            else None
        )
        if found and found.data:
            work = replace(work, looked_up=(*work.looked_up, *found.data["products"]))
            result = check(answer, _evidence(work))
    return work, result


def _evidence(work: TurnWork) -> Evidence:
    recorded = [
        work.requirements.model_dump(mode="json", exclude_defaults=True),
        *(offer.model_dump(mode="json") for offer in (*work.offers, *work.shown_offers)),
    ]
    evidence = collect(
        [(str(m.name), m.text) for m in work.messages if isinstance(m, ToolMessage)],
        _said(work),
        work.products.names.values(),
        recorded,
    )
    add_products(evidence, work.looked_up)
    return evidence


async def run_tools(state: AgentState, runtime: Runtime[TurnContext]) -> dict[str, Any]:
    work, limits = state["work"], runtime.context.limits
    calls = _requested_calls(work)
    to_run = calls[: limits.max_tool_calls_per_round]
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
    if (
        # Not after another step: "back to bộ 1" chose that build, then recorded its budget again.
        work.tool_rounds == 0
        and [call["name"] for call in calls] == [UPDATE_REQUIREMENTS.name]
        and build_tools.is_ready_to_build(work.requirements, requirements, work.active_build)
        and not asks_only_for_a_part(_said(work))
    ):
        # In one turn of six the LLM was asked once more only to call this.
        build = ToolCall(name=build_tools.BUILD_PC, args={}, id=f"{calls[0]['id']}-build", type="tool_call")
        asked = AIMessage(work.messages[-1].text, tool_calls=[*calls, build])
        asked.additional_kwargs = work.messages[-1].additional_kwargs
        work = replace(work, messages=(*work.messages[:-1], asked))
        calls, to_run = [*calls, build], [*to_run, build]
        texts = [texts[0].removesuffix(f"\n{BUILD_AGAIN}"), ""]
    work = replace(work, requirements=requirements)

    shop_calls = [
        (index, call)
        for index, call in enumerate(to_run)
        if call["name"] not in (UPDATE_REQUIREMENTS.name, OFFER_ACTION.name)
    ]
    if any(call["name"] != UPDATE_REQUIREMENTS.name for call in to_run):
        runtime.stream_writer("searching")
    outcomes = await asyncio.gather(
        *(_call(runtime.context, call, work, state["turn_id"]) for _, call in shop_calls)
    )
    for (index, call), outcome in zip(shop_calls, outcomes, strict=True):
        if outcome.data is None:
            failed += 1
            texts[index] = outcome.error
        else:
            work, texts[index] = _take_in(work, call["name"], outcome.data, limits)
    # Last, so that a card can be about the build made in the same step.
    for index, call in enumerate(to_run):
        if call["name"] == OFFER_ACTION.name:
            try:
                offer = await _offer(runtime.context, call, work, state["turn_id"])
                others = tuple(other for other in work.offers if other.id != offer.id)
                work = replace(work, offers=(*others, offer))
                shown = offer_for_model(offer)
                if offer.version and offer.action == ADD_TO_CART and work.accessories:
                    # The LLM offered them itself only now and then, and still spoke of two cards.
                    try:
                        second = await _offer_accessories(runtime.context, work, state["turn_id"])
                    except CannotOfferError as exc:
                        # The card of the PC is still good.
                        shown["no_card_for_accessories"] = str(exc)
                    else:
                        work = replace(work, offers=(*(o for o in work.offers if o.id != second.id), second))
                        shown["second_card"] = offer_for_model(second)["card_shown"]
                        shown["second_card_total"] = vnd(second.total_price)
                        shown["your_answer_must_say"].append(TWO_CARDS)
                texts[index] = compact(shown, limits.max_tool_result_tokens)
            except CannotOfferError as exc:
                failed += 1
                texts[index] = str(exc)
    # Every call needs its answer, or the provider rejects the conversation.
    texts += [f"Not run: at most {limits.max_tool_calls_per_round} calls at once."] * (
        len(calls) - len(to_run)
    )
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
    # The first answer, when no correction came.
    answer = reply.text.strip() or state["work"].sent_back
    if not answer:
        raise EmptyAnswerError(f"finish reason: {reply.response_metadata.get('finish_reason')}")
    work = state["work"]
    products, requirements = work.products, work.requirements
    answer = products.without_codes(answer)
    # Also of a product that was left out of the text: the card says what is right about it.
    cards = products.named_in(answer)
    named = {card.id for card in cards}
    if work.builds:
        # The LLM may leave them out; they are part of what the total pays for.
        looked_up = [products.cards[id_] for id_ in work.accessories if id_ in products.cards]
        cards = [card for card in looked_up if card.id not in named] + cards
    new = _new_build(state)
    answer = "\n\n".join([work.verified_answer or answer, *_left_out(state, answer)])
    return {
        "answer": answer,
        "products": [card.model_dump(mode="json") for card in cards],
        # Compared with an older one, the build that is new still comes first.
        "builds": [
            build.model_dump(mode="json") for build in sorted(work.builds, key=lambda card: card is not new)
        ],
        "offers": [offer.model_dump(mode="json") for offer in work.offers],
        "shown_offers": [offer.model_dump(mode="json") for offer in work.offers or work.shown_offers],
        "active_build": work.active_build.model_dump(mode="json") if work.active_build else None,
        "accessories": [str(id_) for id_ in work.accessories],
        "requirements": requirements.model_dump(mode="json", exclude_defaults=True),
    }


def _new_build(state: AgentState) -> BuildCard | None:
    """The build under discussion, when this turn made or chose it."""
    active, before = state["work"].active_build, state.get("active_build")
    if not active or (before and before["version"] == active.version):
        return None
    return next((card for card in state["work"].builds if card.version == active.version), None)


def _left_out(state: AgentState, answer: str) -> list[str]:
    """What the answer should have said about a build that is new in this turn."""
    work, before = state["work"], state.get("active_build")
    card = _new_build(state)
    if not card or _is_english(_asked(work)):
        return []
    has_accessories = bool(work.accessories or work.requirements.accessories)
    return notes.left_out(
        work.verified_answer or answer, card, is_first=before is None, has_accessories=has_accessories
    )


async def _call(context: TurnContext, call: ToolCall, work: TurnWork, turn_id: str) -> ToolOutcome:
    said = _said(work)
    # Told a use and an amount, the LLM built a PC for "card train AI 20 triệu", whatever the prompt said.
    if call["name"] == build_tools.BUILD_PC and work.active_build is None and asks_only_for_a_part(said):
        return ToolOutcome(None, ONE_PART_WANTED)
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
    found = await context.tools.call(call["name"], arguments, context.access_token)
    if found.data is None:
        return found
    data = found.data
    if call["name"] == build_tools.GET_BUILDS and not data["builds"] and work.active_build:
        # Asked for the list only, the LLM took the price from it and the customer saw no card.
        shown = {"build_id": str(work.active_build.build_id), "versions": [work.active_build.version]}
        now = await context.tools.call(build_tools.GET_BUILDS, shown, context.access_token)
        data = {**data, "builds": now.data["builds"]} if now.data else data
    if (
        call["name"] in WITH_ACCESSORIES
        and data["builds"]
        and work.accessories
        and work.requirements.accessories
    ):
        ids = [str(id_) for id_ in work.accessories]
        picked = await context.tools.call(GET_PRODUCTS, {"product_ids": ids}, context.access_token)
        products = picked.data["products"] if picked.data else []
        # A total without one of them would be wrong.
        if len(products) == len(ids) and all(product.get("price_from") for product in products):
            data = {**data, "accessories": products}
    return ToolOutcome(data)


async def _offer(context: TurnContext, call: ToolCall, work: TurnWork, turn_id: str) -> Offer:
    try:
        arguments = work.products.with_ids(call["args"])
    except UnknownCodeError as exc:
        raise CannotOfferError(f"No card: there is no product code {exc}. Search first.") from exc
    tool, to_read = offer_tool.look_up(arguments, work.active_build)
    found = await context.tools.call(tool, to_read, context.access_token)
    offer = offer_tool.make_offer(arguments, found, turn_id)
    return same_as_before(offer, work.shown_offers, _asked(work))


async def _offer_accessories(context: TurnContext, work: TurnWork, turn_id: str) -> Offer:
    arguments = {"action": ADD_TO_CART, "product_ids": [str(id_) for id_ in work.accessories]}
    tool, to_read = offer_tool.look_up(arguments, work.active_build)
    found = await context.tools.call(tool, to_read, context.access_token)
    return same_as_before(offer_tool.make_offer(arguments, found, turn_id), work.shown_offers, _asked(work))


def _about_cards(work: TurnWork) -> dict[str, str]:
    return {} if work.offers or work.shown_offers else {"button": NO_CARD}


def _take_in(work: TurnWork, tool: str, data: dict[str, Any], limits: Limits) -> tuple[TurnWork, str]:
    """Remembers what a tool returned, and says it to the model."""
    if tool == GET_CART:
        products, shown = cart_for_model(data, work.products)
        return replace(work, products=products), compact(
            shown | _about_cards(work), limits.max_tool_result_tokens
        )
    if tool not in build_tools.ABOUT_A_BUILD:
        if "verdict" in data:
            data = {"fit": build_context.fit_in_words(data["verdict"], data["checks"]), **data}
            del data["verdict"]
        products, shown = work.products.with_codes(data)
        return replace(work, products=products), compact(shown, limits.max_tool_result_tokens)

    cards = tuple(BuildCard.model_validate(build) for build in data["builds"])
    if tool == build_tools.BUILD_PC:
        data = {**data, "not_taken_into_account": build_tools.not_used(work.requirements)}
    if tool == build_tools.GET_SAVED_BUILDS:
        saved = build_context.saved_for_model(data["saved"], work.active_build, needs=bool(cards))
        data = {**data, "saved": saved or "The customer has saved no build."} | _about_cards(work)
    products, shown = build_context.for_model(
        data,
        cards,
        work.products,
        # A saved build was made for another budget.
        budget=None if tool == build_tools.GET_SAVED_BUILDS else work.requirements.budget,
        new_accessories=tool == build_tools.BUILD_PC,
    )
    accessories = work.accessories
    if cards and tool in (build_tools.BUILD_PC, build_tools.GET_SAVED_BUILDS):
        # A saved build is another PC, which these were not picked for.
        accessories = tuple(UUID(str(pick["id"])) for pick in data.get("accessories", []))
    work = replace(work, products=products, builds=cards or work.builds, accessories=accessories)
    if cards and tool in build_tools.ACTIVATING:
        work = replace(work, active_build=build_context.activate(cards[0]))
    return work, compact(shown, limits.max_tool_result_tokens)


def _to_send(work: TurnWork) -> list[BaseMessage]:
    system, *others = work.messages
    if not _is_english(_asked(work)):
        return list(work.messages)
    after_data = [HumanMessage(IN_ENGLISH)] if isinstance(others[-1], ToolMessage) else []
    return [SystemMessage(f"{system.text}\n\n{IN_ENGLISH}"), *others, *after_data]


def _asked(work: TurnWork) -> str:
    """The message being answered."""
    return next(reversed(_said(work)), "")


def _said(work: TurnWork) -> list[str]:
    """Every message of the customer, without what the code said in their place."""
    texts = (message.text for message in work.messages if isinstance(message, HumanMessage))
    return [text for text in texts if not text.startswith(NOT_THE_CUSTOMER)]


def _is_english(text: str) -> bool:
    return len(ENGLISH_WORDS.intersection(re.findall(r"\w+", text.lower()))) >= MIN_ENGLISH_WORDS


def _guesses_the_use(work: TurnWork, known: Requirements, wanted: dict[str, Any]) -> bool:
    """Told only a budget, the LLM recorded office work one time in four, whatever the instructions said."""
    if known.main_needs or known.secondary_needs or not any(wanted.get(name) for name in NEEDS):
        return False
    return names_no_use(_said(work))


def _may_use_tools(work: TurnWork, limits: Limits) -> bool:
    return (
        work.tool_rounds < limits.max_tool_rounds
        and work.failed_rounds < limits.max_failed_tool_rounds
        and work.tool_tokens < limits.max_tool_tokens
    )


def _requested_calls(work: TurnWork) -> list[ToolCall]:
    reply = work.messages[-1]
    return reply.tool_calls if isinstance(reply, AIMessage) else []


async def _shop_tools(tools: ToolGateway) -> list[ToolDefinition]:
    try:
        shop_tools = [build_tools.for_model(tool) for tool in await tools.definitions()]
    except ToolsUnavailableError:
        # The system prompt tells the model what to say when it has no tools.
        return []
    # A card needs what the shop knows, so without the shop there is none.
    return [*shop_tools, OFFER_ACTION]


def _to_messages(prompt: Prompt) -> tuple[BaseMessage, ...]:
    *history, now = (
        HumanMessage(message.content) if message.role == "user" else AIMessage(message.content)
        for message in prompt.messages
    )
    known = [HumanMessage(f"{NOT_THE_CUSTOMER} {prompt.known}")] if prompt.known else []
    # Before the latest turn, not after it: with the data between an answer and the "is it done?" that
    # follows, the LLM lost the thread and answered without reading the cart.
    older, latest = history[:-2], history[-2:]
    return (SystemMessage(prompt.system), *older, *known, *latest, now)
