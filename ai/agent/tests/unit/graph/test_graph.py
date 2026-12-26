import asyncio
from typing import Any, Literal
from uuid import uuid4

import pytest
from fakes import BUILD_ID, TOKEN, FakeTools, Reply, ScriptedModel, built, listed
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import SecretStr

from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.context.requirements import Requirements
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.graph import nodes
from gearpc_agent.graph.builder import AgentGraph, build_graph
from gearpc_agent.graph.nodes import NOT_THE_CUSTOMER, EmptyAnswerError, _to_messages
from gearpc_agent.graph.state import TurnContext, new_turn
from gearpc_agent.limits import DEFAULT_LIMITS, Limits
from gearpc_agent.prompts import system_prompt
from gearpc_agent.tools.gateway import ToolOutcome
from gearpc_agent.tools.requirements import ONE_PART_WANTED

CONFIG: RunnableConfig = {"configurable": {"thread_id": "conversation-1"}}
RTX = listed("RTX 5060")
FOUND = ToolOutcome({"products": [RTX]})
REFUSED = ToolOutcome(None, "no such brand")
SEARCH: Reply = [("search_products", {"query": "rtx"})]


async def answer(
    model: ScriptedModel,
    tools: FakeTools,
    graph: AgentGraph | None = None,
    message: str = "now",
    evidence_mode: Literal["log", "enforce"] = "enforce",
    limits: Limits = DEFAULT_LIMITS,
) -> tuple[str | None, list[str]]:
    """The answer and the pieces of text streamed on the way."""
    pieces = []
    final: dict[str, Any] = {}
    prompt = build_prompt("rules", [CompletedTurn(1, "hello", "earlier answer")], message)
    async for _, payload in (graph or build_graph(InMemorySaver())).astream(
        new_turn("turn-2"),
        CONFIG,
        context=TurnContext(model, tools, prompt, TOKEN, evidence_mode, limits),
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
        [SystemMessage("rules"), HumanMessage("hello"), AIMessage("earlier answer"), HumanMessage("now")]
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


@pytest.mark.parametrize(
    ("message", "english"),
    [
        ("I want a gaming PC for Valorant", True),
        ("Which RTX 5060 is the cheapest?", True),
        ("may choi game the nao cung duoc, 20 trieu", False),
        ("build pc gaming 20 triệu", False),
    ],
)
def test_english_questions_are_answered_in_english(message: str, english: bool) -> None:
    model = ScriptedModel(replies=[SEARCH, "we have it"])
    asyncio.run(answer(model, shop(), message=message))
    last = model.calls[1][-1]
    assert (isinstance(last, HumanMessage) and last.text == nodes.IN_ENGLISH) == english


def test_the_answer_about_picked_parts_has_no_codes_to_copy() -> None:
    model = ScriptedModel(replies=[SEARCH, "they fit"])
    asyncio.run(answer(model, shop(ToolOutcome({"verdict": "verified", "checks": []}))))
    assert "are confirmed" in model.calls[1][-1].text and "verified" not in model.calls[1][-1].text


def test_ctx_05_every_call_gets_exactly_one_result() -> None:
    model = ScriptedModel(replies=[[("search_products", {"query": str(no)}) for no in range(6)], "done"])
    tools = shop()
    asyncio.run(answer(model, tools))

    request = next(
        message for message in model.calls[1] if isinstance(message, AIMessage) and message.tool_calls
    )
    results = [message for message in model.calls[1] if isinstance(message, ToolMessage)]
    assert [result.tool_call_id for result in results] == [call["id"] for call in request.tool_calls]
    assert len(tools.received) == DEFAULT_LIMITS.max_tool_calls_per_round
    assert [result.text.startswith("Not run") for result in results] == [False] * 4 + [True] * 2


def test_tool_rounds_are_limited() -> None:
    model = ScriptedModel(replies=[SEARCH] * DEFAULT_LIMITS.max_tool_rounds + ["enough"])
    tools = shop()
    assert asyncio.run(answer(model, tools))[0] == "enough"
    assert len(tools.received) == DEFAULT_LIMITS.max_tool_rounds
    assert model.tool_choices == ["auto"] * DEFAULT_LIMITS.max_tool_rounds + ["none"]


def test_a_model_that_ignores_the_limit_gets_no_more_tools() -> None:
    tools = shop()
    with pytest.raises(EmptyAnswerError):
        asyncio.run(answer(ScriptedModel(replies=[SEARCH] * 20), tools))
    assert len(tools.received) == DEFAULT_LIMITS.max_tool_rounds


def test_repeated_failures_end_the_search_early() -> None:
    model = ScriptedModel(replies=[SEARCH, SEARCH, "cannot check"])
    assert asyncio.run(answer(model, shop(REFUSED)))[0] == "cannot check"
    assert model.tool_choices == ["auto", "auto", "none"]


def test_large_results_end_the_search_early() -> None:
    large = ToolOutcome({"text": "x" * DEFAULT_LIMITS.max_tool_tokens * 3})
    model = ScriptedModel(replies=[SEARCH, "that is plenty"])
    assert asyncio.run(answer(model, shop(large)))[0] == "that is plenty"
    assert model.tool_choices == ["auto", "none"]


def test_unreachable_shop_still_gets_an_answer() -> None:
    model = ScriptedModel(replies=["cannot check right now"])
    assert asyncio.run(answer(model, FakeTools()))[0] == "cannot check right now"
    assert model.tool_choices == ["auto"]
    assert model.tools_offered == [["update_requirements"]]


def test_a_tool_asked_for_after_the_limit_is_answered_without_it() -> None:
    model = ScriptedModel(replies=[SEARCH, SEARCH, SEARCH, "cannot check"])
    tools = shop(REFUSED)
    assert asyncio.run(answer(model, tools))[0] == "cannot check"
    assert len(tools.received) == DEFAULT_LIMITS.max_failed_tool_rounds
    assert model.calls[-1][-1].text == nodes.ANSWER_NOW


def test_one_empty_reply_is_asked_again() -> None:
    model = ScriptedModel(replies=[SEARCH, "", "we have it"])
    assert asyncio.run(answer(model, shop()))[0] == "we have it"


def test_empty_answer_fails_and_does_not_look_answered() -> None:
    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=["first"]), shop(), graph)
        with pytest.raises(EmptyAnswerError):
            await answer(ScriptedModel(replies=[SEARCH, " ", ""]), shop(), graph)
        return (await graph.aget_state(CONFIG)).values

    # The unfinished work is not kept either.
    assert asyncio.run(run()) == {
        "turn_id": "turn-2",
        "answer": None,
        "products": [],
        "builds": [],
        "offers": [],
        "shown_offers": [],
        "active_build": None,
        "accessories": [],
        "requirements": {},
    }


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
            await answer(ScriptedModel(replies=[budget(5_000_000), " ", " "]), shop(), graph)
        return dict((await graph.aget_state(CONFIG)).values["requirements"])

    assert asyncio.run(run()) == {"budget": 20_000_000}


BUILD: Reply = [("build_pc", {})]
WANTS: Reply = [
    ("build_pc", {}),
    ("update_requirements", {"budget": 30_000_000, "add_main_needs": ["gaming_aaa"], "add_other": ["white"]}),
]


def builder(*outcomes: dict[str, Any]) -> FakeTools:
    return FakeTools({name: ToolOutcome({"builds": list(outcomes)}) for name in ("build_pc", "get_builds")})


def test_a_build_respects_what_was_recorded_in_the_same_step() -> None:
    model, tools = ScriptedModel(replies=[WANTS, "done"]), builder(built(), built(2))
    asyncio.run(answer(model, tools))
    [(name, arguments)] = tools.received
    assert (name, arguments["budget"], arguments["main_needs"]) == ("build_pc", 30_000_000, ["gaming_aaa"])
    results = [message.text for message in model.calls[1] if isinstance(message, ToolMessage)]
    assert '"not_taken_into_account":["white"]' in results[0] and "Recorded" in results[1]


def test_a_build_without_a_budget_never_reaches_the_shop() -> None:
    model, tools = ScriptedModel(replies=[BUILD, "how much?"]), builder(built())
    assert asyncio.run(answer(model, tools))[0] == "how much?"
    assert tools.received == []
    assert "Not known yet: the budget and what the PC is for" in model.calls[1][-1].text


def test_the_build_is_kept_for_the_next_turn_and_as_cards() -> None:
    async def run() -> tuple[dict[str, Any], dict[str, Any]]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=[WANTS, "done"]), builder(built(), built(2)), graph)
        first = (await graph.aget_state(CONFIG)).values
        await answer(ScriptedModel(replies=["you are welcome"]), builder(built()), graph)
        return first, (await graph.aget_state(CONFIG)).values

    first, second = asyncio.run(run())
    assert [build["version"] for build in first["builds"]] == [1, 2]
    assert (first["active_build"]["build_id"], first["active_build"]["version"]) == (BUILD_ID, 1)
    assert "price" not in str(first["active_build"])
    assert second["builds"] == [] and second["active_build"] == first["active_build"]


def test_the_model_is_told_when_the_build_no_longer_follows_the_wishes() -> None:
    look: tuple[str, dict[str, Any]] = ("get_builds", {"versions": [1]})
    more_ram: Reply = [("update_requirements", {"min_ram_gb": 32}), look]
    note: Reply = [("update_requirements", {"add_other": ["quiet"]})]
    model = ScriptedModel(replies=[WANTS, more_ram, note, "done"])
    found = ToolOutcome({"builds": [built()]})
    asyncio.run(answer(model, FakeTools({"build_pc": found, "get_builds": found})))
    texts = [message.text for message in model.calls[-1] if isinstance(message, ToolMessage)]
    assert [nodes.BUILD_AGAIN in text for text in texts] == [False, False, True, False, False]


def test_the_code_builds_when_nothing_is_left_to_decide() -> None:
    """The LLM often only recorded the wishes, and was then asked once more to hear that it wants a build."""
    first: Reply = [("update_requirements", {"budget": 20_000_000, "add_main_needs": ["coding"]})]
    changed: Reply = [("update_requirements", {"budget": 25_000_000})]
    tools, graph = builder(built()), build_graph(InMemorySaver())
    model = ScriptedModel(replies=[first, "here", changed, "and here"])
    asyncio.run(answer(model, tools, graph, "máy lập trình 20 triệu"))
    asyncio.run(answer(model, tools, graph, "25 triệu đi"))

    assert [arguments["budget"] for _, arguments in tools.received] == [20_000_000, 25_000_000]
    assert len(model.calls) == 4
    asked, *results = model.calls[1][-3:]
    assert isinstance(asked, AIMessage)
    assert [call["id"] for call in asked.tool_calls] == [
        result.tool_call_id for result in results if isinstance(result, ToolMessage)
    ]
    assert nodes.BUILD_AGAIN not in model.calls[3][-2].text


def test_looking_at_other_versions_does_not_switch_to_them() -> None:
    look: Reply = [("get_builds", {"versions": [2]})]
    tools = FakeTools(
        {
            "build_pc": ToolOutcome({"builds": [built()]}),
            "get_builds": ToolOutcome({"builds": [built(2)], "versions": []}),
        }
    )

    async def run() -> dict[str, Any]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=[WANTS, look, "done"]), tools, graph)
        return dict((await graph.aget_state(CONFIG)).values)

    state = asyncio.run(run())
    assert tools.received[1] == ("get_builds", {"versions": [2], "build_id": BUILD_ID})
    assert state["active_build"]["version"] == 1
    assert [build["version"] for build in state["builds"]] == [2]


@pytest.mark.parametrize(("message", "built_"), [("25 triệu", False), ("25 triệu, làm văn phòng", True)])
def test_a_use_the_customer_never_named_is_not_recorded(message: str, built_: bool) -> None:
    wishes = ("update_requirements", {"budget": 25_000_000, "add_main_needs": ["office"]})
    model, tools = ScriptedModel(replies=[[wishes, ("build_pc", {})], "answer"]), builder(built())
    asyncio.run(answer(model, tools, message=message))
    recorded = next(m.text for m in model.calls[1] if isinstance(m, ToolMessage))
    assert "at most 25000000 VND" in recorded
    assert ("Do not guess" in recorded, bool(tools.received)) == (not built_, built_)


def test_cart_01_an_offer_reads_the_shop_and_changes_nothing() -> None:
    offer: Reply = [("offer_action", {"action": "save_build", "name": "Máy của Minh"})]
    tools = builder(built())

    async def run() -> tuple[ScriptedModel, dict[str, Any]]:
        graph = build_graph(InMemorySaver())
        await answer(ScriptedModel(replies=[WANTS, "done"]), tools, graph)
        model = ScriptedModel(replies=[offer, "press the button"])
        await answer(model, tools, graph, "save it")
        return model, (await graph.aget_state(CONFIG)).values

    model, state = asyncio.run(run())
    assert [name for name, _ in tools.received] == ["build_pc", "get_builds"]
    assert "NOT saved yet" in model.calls[1][-1].text
    [card] = state["offers"]
    assert (card["action"], card["name"], card["version"]) == ("save_build", "Máy của Minh", 1)
    assert state["builds"] == []


def test_an_offer_follows_the_build_made_in_the_same_step() -> None:
    offer = ("offer_action", {"action": "add_to_cart"})
    build: tuple[str, dict[str, Any]] = ("build_pc", {})
    wishes = ("update_requirements", {"budget": 30_000_000, "add_main_needs": ["ai"]})
    tools = builder(built())
    model = ScriptedModel(replies=[[offer, build, wishes], "press the button"])
    asyncio.run(answer(model, tools))
    assert tools.received[-1] == ("get_builds", {"build_id": BUILD_ID, "versions": [1]})
    offered = [m.text for m in model.calls[1] if isinstance(m, ToolMessage) and m.name == "offer_action"]
    assert "NOT in the cart yet" in offered[0]


def test_a_button_that_is_not_there_is_corrected() -> None:
    offer: Reply = [("offer_action", {"action": "save_build"})]
    model = ScriptedModel(replies=[WANTS, "Bạn hãy bấm vào nút lưu nhé", offer, "Bấm nút trên thẻ nhé"])
    text, _ = asyncio.run(answer(model, builder(built()), message="lưu chưa"))
    assert text == "Bấm nút trên thẻ nhé"
    assert model.calls[2][-1].text == nodes.NO_BUTTON
    assert len(model.calls) == 4


def test_no_pc_is_built_for_a_customer_who_asked_for_a_part() -> None:
    model, tools = ScriptedModel(replies=[WANTS, "cards"]), builder(built())
    asyncio.run(answer(model, tools, message="card train AI 20 triệu"))
    assert tools.received == []
    assert any(m.text == ONE_PART_WANTED for m in model.calls[1])


WRONG = "RTX 5060 giá 9.990.000đ. Card đang còn hàng."
RIGHT = "RTX 5060 giá 14.990.000đ."


def test_an_answer_without_evidence_is_corrected_once() -> None:
    model = ScriptedModel(replies=[SEARCH, WRONG, RIGHT])
    text, _ = asyncio.run(answer(model, shop()))

    assert text == RIGHT
    told = model.calls[-1][-1].text
    assert told.startswith(nodes.NOT_THE_CUSTOMER)
    assert "9.990.000" in told
    assert model.tool_choices[-1] == "auto"


def test_the_correction_may_look_something_up() -> None:
    model = ScriptedModel(replies=[WRONG, SEARCH, RIGHT])
    assert asyncio.run(answer(model, shop()))[0] == RIGHT


def test_what_is_still_wrong_is_left_out() -> None:
    model = ScriptedModel(replies=[SEARCH, WRONG, WRONG])
    assert asyncio.run(answer(model, shop()))[0] == "Card đang còn hàng."
    assert len(model.calls) == 3


def test_nothing_left_says_so_in_the_language_of_the_customer() -> None:
    wrong = "RTX 5060 giá 9.990.000đ."

    def run(message: str) -> str | None:
        model = ScriptedModel(replies=[SEARCH, wrong, wrong])
        return asyncio.run(answer(model, shop(), message=message))[0]

    assert run("giá card bao nhiêu") == nodes.NOTHING_LEFT[True]
    assert run("how much is this card") == nodes.NOTHING_LEFT_ENGLISH[True]


def test_the_first_answer_is_used_when_no_correction_comes() -> None:
    model = ScriptedModel(replies=[SEARCH, WRONG, " ", " "])
    assert asyncio.run(answer(model, shop()))[0] == "Card đang còn hàng."


def test_log_mode_changes_nothing(caplog: pytest.LogCaptureFixture) -> None:
    model = ScriptedModel(replies=[SEARCH, WRONG])
    assert asyncio.run(answer(model, shop(), evidence_mode="log"))[0] == WRONG
    assert "price '9.990.000'" in caplog.text


def test_a_failed_correction_does_not_lose_the_answer() -> None:
    model = ScriptedModel(replies=[SEARCH, WRONG, ConnectionError("rate limit")])
    assert asyncio.run(answer(model, shop()))[0] == "Card đang còn hàng."


def test_a_correction_that_fails_after_a_lookup_keeps_what_is_now_proven() -> None:
    model = ScriptedModel(replies=[RIGHT, SEARCH, ConnectionError("rate limit")])
    assert asyncio.run(answer(model, shop()))[0] == RIGHT


def test_a_slow_correction_is_not_waited_for() -> None:
    no_time = DEFAULT_LIMITS.model_copy(update={"correction_timeout_seconds": 0})
    model = ScriptedModel(replies=[SEARCH, WRONG, RIGHT])
    assert asyncio.run(answer(model, shop(), limits=no_time))[0] == "Card đang còn hàng."


def test_a_failure_before_the_first_answer_still_fails_the_turn() -> None:
    with pytest.raises(ConnectionError):
        asyncio.run(answer(ScriptedModel(replies=[SEARCH, ConnectionError("rate limit")]), shop()))


@pytest.mark.parametrize("rounds", [1, 8])
def test_the_number_of_tool_rounds_is_a_setting(rounds: int) -> None:
    model = ScriptedModel(replies=[SEARCH] * rounds + [WRONG, RIGHT])
    tools = shop()
    limits = Limits(max_tool_rounds=rounds, max_tool_tokens=100_000)
    assert asyncio.run(answer(model, tools, limits=limits))[0] == RIGHT
    assert [name for name, _ in tools.received].count("search_products") == rounds


def test_accessories_come_with_their_cards_and_the_whole_total() -> None:
    screen = {**listed("Screen 27 inch FHD IPS", price_from=3_000_000), "kind": "monitor"}
    tools = FakeTools({"build_pc": ToolOutcome({"builds": [built()], "accessories": [screen]})})
    wishes: tuple[str, dict[str, Any]] = (
        "update_requirements",
        {"budget": 30_000_000, "add_main_needs": ["coding"], "add_accessories": ["monitor"]},
    )
    # The card comes also when the answer does not name it.
    text = "Bộ 1 giá 16.000.000đ, cả màn hình 3.000.000đ là 19.000.000đ."
    model = ScriptedModel(replies=[[wishes, ("build_pc", {})], text])
    graph = build_graph(InMemorySaver())
    said, _ = asyncio.run(answer(model, tools, graph))
    assert tools.received[0][1]["accessories"] == ["monitor"]
    # Not sent back: every amount is in what the LLM read.
    assert said == text and len(model.calls) == 2
    products = graph.get_state(CONFIG).values["products"]
    assert [product["name"] for product in products] == ["Screen 27 inch FHD IPS"]


@pytest.mark.parametrize(
    ("stock", "totals", "said"),
    [(2, [16_000_000, 3_000_000], "there are two cards"), (0, [16_000_000], "no_card_for_accessories")],
)
def test_the_accessories_get_a_second_card_in_a_later_turn(stock: int, totals: list[int], said: str) -> None:
    variant = {"id": str(uuid4()), "options": [], "price": 3_000_000, "stock": stock, "warranty_months": 24}
    screen = {**listed("Screen 27 inch FHD IPS", price_from=3_000_000), "variants": [variant]}
    picked = {"builds": [built()], "accessories": [{**screen, "kind": "monitor"}]}
    tools = FakeTools(
        {
            "build_pc": ToolOutcome(picked),
            "get_builds": ToolOutcome({"builds": [built()]}),
            "get_products": ToolOutcome({"products": [screen]}),
        }
    )
    wishes: tuple[str, dict[str, Any]] = (
        "update_requirements",
        {"budget": 30_000_000, "add_main_needs": ["coding"], "add_accessories": ["monitor"]},
    )
    graph = build_graph(InMemorySaver())
    asyncio.run(answer(ScriptedModel(replies=[[wishes, ("build_pc", {})], "here"]), tools, graph))
    model = ScriptedModel(replies=[[("offer_action", {"action": "add_to_cart"})], "two cards"])
    asyncio.run(answer(model, tools, graph, "add everything"))

    offers = graph.get_state(CONFIG).values["offers"]
    assert [offer["total_price"] for offer in offers] == totals
    assert said in model.calls[1][-1].text


def test_what_changes_comes_after_what_a_later_turn_sends_again() -> None:
    """Gemini charges a tenth for a start it has seen: the rules, and the turns that are over."""
    turns = [CompletedTurn(1, "hello", "older answer"), CompletedTurn(2, "and?", "answer")]
    wanted = Requirements(budget=20_000_000)
    messages = _to_messages(build_prompt("rules", turns, "now", wanted))
    known = messages[3]
    assert known.text.startswith(NOT_THE_CUSTOMER) and "20000000" in known.text
    # The latest answer stays next to the message that replies to it.
    others = [message.text for message in messages if message is not known]
    assert others == ["rules", "hello", "older answer", "and?", "answer", "now"]


def test_the_code_does_not_build_over_a_build_that_was_just_chosen() -> None:
    choose: Reply = [("choose_build", {"version": 1})]
    budget: Reply = [("update_requirements", {"budget": 30_000_000})]
    found = ToolOutcome({"builds": [built()]})
    tools = FakeTools({"build_pc": found, "choose_build": found})
    model = ScriptedModel(replies=[WANTS, choose, budget, "back to the first"])
    asyncio.run(answer(model, tools))
    assert [name for name, _ in tools.received] == ["build_pc", "choose_build"]


def test_the_list_of_versions_comes_with_the_build_under_discussion() -> None:
    versions = [{"version": 1, "total_price": 16_000_000}]
    listed_only, full = ToolOutcome({"builds": [], "versions": versions}), ToolOutcome({"builds": [built()]})

    class Shop(FakeTools):
        async def call(self, name: str, arguments: dict[str, Any], access_token: SecretStr) -> ToolOutcome:
            self.received.append((name, arguments))
            return listed_only if name == "get_builds" and not arguments.get("versions") else full

    graph, tools = build_graph(InMemorySaver()), Shop()
    asyncio.run(answer(ScriptedModel(replies=[WANTS, "here"]), tools, graph))
    price = "Bộ 1 giá 16.000.000đ."
    model = ScriptedModel(replies=[[("get_builds", {})], price])
    said, _ = asyncio.run(answer(model, tools, graph, "bộ này giá bao nhiêu"))
    # Not a new build: nothing is added about it.
    assert said == price
    assert [build["version"] for build in graph.get_state(CONFIG).values["builds"]] == [1]
    assert tools.received[-1][1]["versions"] == [1]


def test_a_later_turn_knows_what_is_left_after_the_accessories() -> None:
    screen = {**listed("Screen 27 inch FHD IPS", price_from=3_000_000), "kind": "monitor"}
    tools = FakeTools(
        {
            "build_pc": ToolOutcome({"builds": [built()], "accessories": [screen]}),
            "get_builds": ToolOutcome({"builds": [built()]}),
            "get_products": ToolOutcome({"products": [screen]}),
        }
    )
    wishes: tuple[str, dict[str, Any]] = (
        "update_requirements",
        {"budget": 30_000_000, "add_main_needs": ["coding"], "add_accessories": ["monitor"]},
    )
    graph = build_graph(InMemorySaver())
    asyncio.run(answer(ScriptedModel(replies=[[wishes, ("build_pc", {})], "here"]), tools, graph))
    left = "Bạn còn dư 11.000.000đ."
    model = ScriptedModel(replies=[[("get_builds", {"versions": [1]})], left])
    said, _ = asyncio.run(answer(model, tools, graph, "còn dư bao nhiêu"))
    assert '"budget_left":"11.000.000đ"' in model.calls[1][-1].text.replace(": ", ":")
    assert said == left and len(model.calls) == 2


def test_a_new_build_that_is_not_confirmed_is_never_kept_quiet() -> None:
    unsure = built(verdict="needs_check", checks=["UNKNOWN: Chưa rõ nguồn."])
    model = ScriptedModel(replies=[WANTS, "Mình đã ráp xong."])
    said, _ = asyncio.run(answer(model, builder(unsure), message="ráp máy lập trình 30 triệu"))
    assert said and said.startswith("Mình đã ráp xong.\n\nLưu ý: bộ 1 chưa được xác nhận")


def test_the_new_build_comes_before_the_one_it_is_compared_with() -> None:
    tools = FakeTools(
        {
            "build_pc": ToolOutcome({"builds": [built()]}),
            "change_build": ToolOutcome({"builds": [built(4)]}),
            "get_builds": ToolOutcome({"builds": [built(), built(4)]}),
        }
    )
    graph = build_graph(InMemorySaver())
    asyncio.run(answer(ScriptedModel(replies=[WANTS, "here"]), tools, graph))
    compare: list[Reply] = [[("change_build", {})], [("get_builds", {"versions": [1, 4]})], "Đã đổi."]
    asyncio.run(answer(ScriptedModel(replies=compare), tools, graph, "đổi case trắng"))
    assert [build["version"] for build in graph.get_state(CONFIG).values["builds"]] == [4, 1]
