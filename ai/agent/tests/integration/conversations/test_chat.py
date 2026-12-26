import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fakes import TOKEN, FakeTools, ScriptedModel, built, listed
from langchain_core.messages import BaseMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool
from redis.asyncio import Redis

from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.conversations.chat import (
    ChatEvent,
    ChatService,
    Completed,
    Delta,
    Failed,
    Searching,
    Started,
)
from gearpc_agent.conversations.deletion import delete_conversation
from gearpc_agent.conversations.errors import (
    ChatUnavailableError,
    ConversationBusyError,
    ConversationNotFoundError,
    RequestConflictError,
    TooManyTurnsError,
)
from gearpc_agent.conversations.quota import TurnQuota
from gearpc_agent.conversations.repository import ConversationRepository, Turn
from gearpc_agent.conversations.turns import RunningTurn, TurnRepository
from gearpc_agent.graph.builder import AgentGraph, build_graph, thread_config
from gearpc_agent.graph.nodes import NOT_THE_CUSTOMER
from gearpc_agent.graph.state import TurnContext, new_turn
from gearpc_agent.limits import DEFAULT_LIMITS, Limits
from gearpc_agent.tools.gateway import ToolOutcome

USER = uuid4()
RTX = listed("RTX 5060")
NO_QUOTA = TurnQuota(Redis(), Limits(chat_turns_per_minute=0, chat_turns_per_day=0))
FOUND = ToolOutcome({"products": [RTX]})
SEARCH = [("search_products", {"query": "rtx"})]


def known(messages: Sequence[BaseMessage]) -> str:
    """What the code told the model about this customer."""
    return next(message.text for message in messages if message.text.startswith(NOT_THE_CUSTOMER))


@dataclass
class World:
    pool: Any
    checkpointer: AsyncPostgresSaver
    conversations: ConversationRepository
    turns: TurnRepository
    graph: AgentGraph
    conversation: UUID
    tools: FakeTools = field(default_factory=FakeTools)

    def chat(
        self, model: ScriptedModel | None, *, quota: TurnQuota = NO_QUOTA, limits: Limits = DEFAULT_LIMITS
    ) -> ChatService:
        """A separate service each time, as in another process."""
        return ChatService(
            self.conversations, self.turns, self.graph, self.tools, model, quota, limits=limits
        )

    async def saved(self) -> list[Turn]:
        found = await self.conversations.latest_turns(self.conversation, USER, before_turn_no=None, limit=50)
        assert found is not None
        return found[::-1]

    async def expire_leases(self) -> None:
        async with self.pool.connection() as connection:
            await connection.execute(
                "UPDATE conversation_turns SET lease_expires_at = now() - interval '1 second'"
                " WHERE status = 'running'"
            )


type Scenario = Callable[[World], Awaitable[None]]
type Run = Callable[[Scenario], None]


@pytest.fixture
def run(alembic_config: Config) -> Run:
    command.upgrade(alembic_config, "head")

    async def with_world(scenario: Scenario) -> None:
        pool: AsyncConnectionPool[AsyncConnection[DictRow]] = AsyncConnectionPool(
            alembic_config.attributes["database_url"],
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            open=False,
        )
        async with pool:
            checkpointer = AsyncPostgresSaver(pool)
            await checkpointer.setup()
            conversations = ConversationRepository(pool)
            created = await conversations.create(USER)
            await scenario(
                World(
                    pool,
                    checkpointer,
                    conversations,
                    TurnRepository(pool),
                    build_graph(checkpointer),
                    created.id,
                )
            )

    # psycopg's async mode needs this loop on Windows; see EVENT_LOOP in main.py.
    return lambda scenario: asyncio.run(
        asyncio.wait_for(with_world(scenario), 30), loop_factory=asyncio.SelectorEventLoop
    )


async def admitted() -> None:
    """No limit on messages."""


async def collect(events: AsyncIterator[ChatEvent]) -> list[ChatEvent]:
    return [event async for event in events]


def test_answer_is_streamed_then_saved(run: Run) -> None:
    async def scenario(world: World) -> None:
        chat = world.chat(ScriptedModel(replies=["hello there"]))
        events = await collect(
            await chat.start(world.conversation, USER, uuid4(), "  first\nquestion ", TOKEN)
        )

        started, *deltas, completed = events
        assert isinstance(started, Started) and started.turn_no == 1
        assert [event.text for event in deltas if isinstance(event, Delta)] == ["hello ", "there "]
        assert isinstance(completed, Completed)
        assert (completed.turn.status, completed.turn.assistant_text) == ("completed", "hello there")
        assert await world.saved() == [completed.turn]
        listed = await world.conversations.list_for_user(USER, offset=0, limit=1)
        assert listed[0].title == "first question"

    run(scenario)


def test_ctx_03_turn_12_is_sent_with_the_nine_turns_before_it(run: Run) -> None:
    async def scenario(world: World) -> None:
        model = ScriptedModel(replies=[f"answer-{no}" for no in range(1, 13)])
        for no in range(1, 13):
            await collect(
                await world.chat(model).start(world.conversation, USER, uuid4(), f"question-{no}", TOKEN)
            )
        expected = [text for no in range(3, 12) for text in (f"question-{no}", f"answer-{no}")]
        assert [message.text for message in model.calls[-1][1:]] == [*expected, "question-12"]

    run(scenario)


def test_conc_01_second_message_is_refused_while_the_first_is_answered(run: Run) -> None:
    async def scenario(world: World) -> None:
        gate = asyncio.Event()
        model = ScriptedModel(replies=["one", "two"], gate=gate)
        first = await world.chat(model).start(world.conversation, USER, uuid4(), "first", TOKEN)
        with pytest.raises(ConversationBusyError):
            await world.chat(model).start(world.conversation, USER, uuid4(), "second", TOKEN)

        other = await world.conversations.create(USER)
        elsewhere = await world.chat(model).start(other.id, USER, uuid4(), "another conversation", TOKEN)
        gate.set()
        assert isinstance((await collect(first))[-1], Completed)
        assert isinstance((await collect(elsewhere))[-1], Completed)
        assert [turn.user_text for turn in await world.saved()] == ["first"]

    run(scenario)


def test_conc_01_simultaneous_messages_start_exactly_one_turn(run: Run) -> None:
    async def scenario(world: World) -> None:
        results = await asyncio.gather(
            *(
                world.turns.begin(world.conversation, USER, uuid4(), f"message {no}", admitted)
                for no in range(4)
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(result, RunningTurn) for result in results) == 1
        assert sum(isinstance(result, ConversationBusyError) for result in results) == 3

    run(scenario)


def test_conc_02_same_request_is_replayed_not_answered_again(run: Run) -> None:
    async def scenario(world: World) -> None:
        gate, request = asyncio.Event(), uuid4()
        model = ScriptedModel(replies=["only once"], gate=gate)
        first = await world.chat(model).start(world.conversation, USER, request, "hi", TOKEN)
        with pytest.raises(ConversationBusyError):
            await world.chat(model).start(world.conversation, USER, request, "hi", TOKEN)
        gate.set()
        original = (await collect(first))[-1]

        started, completed = await collect(
            await world.chat(model).start(world.conversation, USER, request, "hi", TOKEN)
        )
        assert isinstance(started, Started)
        assert completed == original
        assert len(model.calls) == 1
        assert len(await world.saved()) == 1
        with pytest.raises(RequestConflictError):
            await world.chat(model).start(world.conversation, USER, request, "something else", TOKEN)

    run(scenario)


def test_failed_turn_is_retried_by_the_same_request(run: Run) -> None:
    async def scenario(world: World) -> None:
        request = uuid4()
        chat = world.chat(ScriptedModel(replies=[RuntimeError("provider down"), "better now", "next"]))
        assert isinstance(
            (await collect(await chat.start(world.conversation, USER, request, "hi", TOKEN)))[-1], Failed
        )
        [failed] = await world.saved()
        assert (failed.status, failed.assistant_text) == ("failed", None)

        await collect(await chat.start(world.conversation, USER, request, "hi", TOKEN))
        [retried] = await world.saved()
        assert (retried.id, retried.status) == (failed.id, "completed")

    run(scenario)


def test_failed_turn_is_not_retried_once_the_conversation_moved_on(run: Run) -> None:
    async def scenario(world: World) -> None:
        request = uuid4()
        chat = world.chat(ScriptedModel(replies=[RuntimeError("provider down"), "next"]))
        await collect(await chat.start(world.conversation, USER, request, "hi", TOKEN))
        await collect(await chat.start(world.conversation, USER, uuid4(), "never mind", TOKEN))
        with pytest.raises(RequestConflictError):
            await chat.start(world.conversation, USER, request, "hi", TOKEN)

    run(scenario)


def test_tool_01_slow_answer_is_cut_off(run: Run) -> None:
    limits = DEFAULT_LIMITS.model_copy(update={"turn_timeout_seconds": 0.2})

    async def scenario(world: World) -> None:
        chat = world.chat(ScriptedModel(replies=["too late"], gate=asyncio.Event()), limits=limits)
        assert isinstance(
            (await collect(await chat.start(world.conversation, USER, uuid4(), "hi", TOKEN)))[-1], Failed
        )
        assert [turn.status for turn in await world.saved()] == ["failed"]

    run(scenario)


def test_answer_is_saved_even_if_the_client_disconnects(run: Run) -> None:
    async def scenario(world: World) -> None:
        gate = asyncio.Event()
        chat = world.chat(ScriptedModel(replies=["still here"], gate=gate))
        events = await chat.start(world.conversation, USER, uuid4(), "hi", TOKEN)
        await anext(events)
        await events.aclose()  # type: ignore[attr-defined]  # an async generator underneath
        gate.set()
        await asyncio.gather(*chat._tasks)
        assert [turn.assistant_text for turn in await world.saved()] == ["still here"]

    run(scenario)


def test_shutdown_marks_running_turns_failed(run: Run) -> None:
    async def scenario(world: World) -> None:
        chat = world.chat(ScriptedModel(replies=[], gate=asyncio.Event()))
        events = await chat.start(world.conversation, USER, uuid4(), "hi", TOKEN)
        await anext(events)
        await asyncio.sleep(0)
        await chat.close()
        assert isinstance((await collect(events))[-1], Failed)
        assert [turn.status for turn in await world.saved()] == ["failed"]

    run(scenario)


def test_persist_02_crash_after_the_checkpoint_keeps_the_answer(run: Run) -> None:
    async def scenario(world: World) -> None:
        request = uuid4()
        turn = await world.turns.begin(world.conversation, USER, request, "hi", admitted)
        assert isinstance(turn, RunningTurn)
        world.tools = FakeTools({"search_products": FOUND})
        model = ScriptedModel(replies=[SEARCH, f"take the {RTX['name']}"])
        async for _ in world.graph.astream(
            new_turn(str(turn.id)),
            thread_config(world.conversation),
            context=TurnContext(model, world.tools, build_prompt("rules", [], "hi"), TOKEN),
            stream_mode=["messages", "custom"],
        ):
            pass

        # The process dies here. Until its lease runs out nobody may assume that.
        with pytest.raises(ConversationBusyError):
            await world.chat(model).start(world.conversation, USER, request, "hi", TOKEN)
        await world.expire_leases()
        events = await collect(await world.chat(model).start(world.conversation, USER, request, "hi", TOKEN))

        assert isinstance(events[-1], Completed)
        assert (events[-1].turn.id, events[-1].turn.assistant_text) == (turn.id, "take the RTX 5060")
        assert [card.name for card in events[-1].turn.products] == ["RTX 5060"]
        assert len(model.calls) == 2
        assert len(await world.saved()) == 1

    run(scenario)


def test_persist_02_crash_before_the_answer_runs_the_same_turn_again(run: Run) -> None:
    async def scenario(world: World) -> None:
        model = ScriptedModel(replies=["turn one", "turn two"])
        await collect(await world.chat(model).start(world.conversation, USER, uuid4(), "one", TOKEN))
        request = uuid4()
        crashed = await world.turns.begin(world.conversation, USER, request, "two", admitted)
        assert isinstance(crashed, RunningTurn)
        await world.expire_leases()

        await collect(await world.chat(model).start(world.conversation, USER, request, "two", TOKEN))

        # In particular, the answer of turn one, still in the checkpoint, was not taken for turn two.
        assert [turn.assistant_text for turn in await world.saved()] == ["turn one", "turn two"]
        assert await world.turns.complete(crashed, "from the crashed attempt", [], [], []) is None

    run(scenario)


def test_conversation_cannot_be_deleted_while_answering(run: Run) -> None:
    async def scenario(world: World) -> None:
        await world.turns.begin(world.conversation, USER, uuid4(), "hi", admitted)
        with pytest.raises(ConversationBusyError):
            await delete_conversation(world.conversations, world.checkpointer, world.conversation, USER)
        assert not await world.conversations.delete(world.conversation, USER)

        await world.expire_leases()
        await delete_conversation(world.conversations, world.checkpointer, world.conversation, USER)
        assert not await world.conversations.exists(world.conversation, USER)

    run(scenario)


def test_auth_01_nobody_chats_in_another_users_conversation(run: Run) -> None:
    async def scenario(world: World) -> None:
        chat = world.chat(ScriptedModel(replies=[]))
        with pytest.raises(ConversationNotFoundError):
            await chat.start(world.conversation, uuid4(), uuid4(), "hi", TOKEN)
        assert await world.saved() == []

    run(scenario)


def test_without_a_model_nothing_is_started(run: Run) -> None:
    async def scenario(world: World) -> None:
        with pytest.raises(ChatUnavailableError):
            await world.chat(None).start(world.conversation, USER, uuid4(), "hi", TOKEN)
        assert await world.saved() == []

    run(scenario)


def test_turn_with_tools_saves_only_the_final_answer(run: Run) -> None:
    async def scenario(world: World) -> None:
        world.tools = FakeTools({"search_products": FOUND})
        model = ScriptedModel(replies=[SEARCH, "we have it"])
        events = await collect(
            await world.chat(model).start(world.conversation, USER, uuid4(), "rtx?", TOKEN)
        )
        assert isinstance(events[1], Searching)
        assert isinstance(events[-1], Completed)
        [turn] = await world.saved()
        # The answer does not name the product, so there is no card for it.
        assert (turn.assistant_text, turn.products) == ("we have it", [])
        assert world.tools.received == [("search_products", {"query": "rtx"})]

    run(scenario)


def test_named_products_are_saved_and_known_in_the_next_turn(run: Run) -> None:
    async def scenario(world: World) -> None:
        world.tools = FakeTools({"search_products": FOUND, "get_products": FOUND})
        model = ScriptedModel(
            replies=[SEARCH, "we have the RTX 5060", [("get_products", {"product_ids": ["p1"]})], "197 mm"]
        )
        chat = world.chat(model)
        first = await collect(await chat.start(world.conversation, USER, uuid4(), "rtx?", TOKEN))
        await collect(await chat.start(world.conversation, USER, uuid4(), "how long is it?", TOKEN))

        assert isinstance(first[-1], Completed)
        [card] = first[-1].turn.products
        assert (str(card.id), card.price_from, card.slug) == (RTX["id"], RTX["price_from"], RTX["slug"])
        assert [turn.products for turn in await world.saved()] == [[card], []]
        assert "p1 = RTX 5060" in known(model.calls[2])
        assert world.tools.received[-1] == ("get_products", {"product_ids": [RTX["id"]]})

    run(scenario)


def test_state_01_persist_01_budget_outlives_the_window_and_a_restart(run: Run) -> None:
    async def scenario(world: World) -> None:
        budget = [("update_requirements", {"budget": 20_000_000, "budget_for": "whole PC"})]
        model = ScriptedModel(replies=[budget, "ok"] + ["ok"] * 15)
        for no in range(1, 17):
            # A new service each time, as after a restart.
            events = await collect(
                await world.chat(model).start(world.conversation, USER, uuid4(), f"question-{no}", TOKEN)
            )
            assert isinstance(events[-1], Completed)
        last = model.calls[-1]
        assert "question-1" not in [message.text for message in last]
        assert "at most 20000000 VND for whole PC" in known(last)

    run(scenario)


def test_a_build_is_saved_as_a_card_and_stays_under_discussion(run: Run) -> None:
    async def scenario(world: World) -> None:
        world.tools = FakeTools({"build_pc": ToolOutcome({"builds": [built(), built(2)]})})
        wants = ("update_requirements", {"budget": 30_000_000, "add_main_needs": ["ai"]})
        model = ScriptedModel(replies=[[wants, ("build_pc", {})], "here it is", "ok"])
        request = uuid4()
        events = await collect(
            await world.chat(model).start(world.conversation, USER, request, "pc for AI", TOKEN)
        )
        await collect(await world.chat(model).start(world.conversation, USER, uuid4(), "thanks", TOKEN))

        assert isinstance(events[-1], Completed)
        first, second = await world.saved()
        assert [build.version for build in first.builds] == [1, 2]
        assert first.builds == events[-1].turn.builds
        assert second.builds == []
        assert "Version 1:" in known(model.calls[-1])
        # The customer's token is used, never kept.
        async with world.pool.connection() as connection:
            for table in ("checkpoint_blobs", "checkpoint_writes"):
                rows = await (await connection.execute(f"SELECT blob FROM {table}")).fetchall()  # noqa: S608
                assert all(TOKEN.get_secret_value().encode() not in (row["blob"] or b"") for row in rows)

    run(scenario)


def test_an_offer_is_kept_with_the_answer(run: Run) -> None:
    async def scenario(world: World) -> None:
        outcome = ToolOutcome({"builds": [built()]})
        world.tools = FakeTools({"build_pc": outcome, "get_builds": outcome})
        wants = ("update_requirements", {"budget": 30_000_000, "add_main_needs": ["ai"]})
        offer = ("offer_action", {"action": "add_to_cart"})
        model = ScriptedModel(replies=[[wants, ("build_pc", {}), offer], "press the button"])
        events = await collect(
            await world.chat(model).start(world.conversation, USER, uuid4(), "pc for AI, to my cart", TOKEN)
        )

        assert isinstance(events[-1], Completed)
        [turn] = await world.saved()
        [card] = turn.offers
        assert (card.action, card.total_price, len(card.items)) == ("add_to_cart", 16_000_000, 2)
        assert events[-1].turn.offers == [card]

    run(scenario)


class CountingQuota(TurnQuota):
    """Refuses after `places` messages."""

    def __init__(self, places: int) -> None:
        super().__init__(Redis(), DEFAULT_LIMITS)
        self.places = places

    async def take(self, user_id: UUID) -> None:
        if not self.places:
            raise TooManyTurnsError(retry_after=42)
        self.places -= 1


def test_a_message_over_the_limit_leaves_no_trace(run: Run) -> None:
    async def scenario(world: World) -> None:
        chat = world.chat(ScriptedModel(replies=["one"]), quota=CountingQuota(1))
        await collect(await chat.start(world.conversation, USER, uuid4(), "first", TOKEN))
        refused = uuid4()
        with pytest.raises(TooManyTurnsError):
            await chat.start(world.conversation, USER, refused, "second", TOKEN)
        assert [turn.user_text for turn in await world.saved()] == ["first"]

        # The same request is answered once there is room again.
        chat = world.chat(ScriptedModel(replies=["two"]), quota=CountingQuota(1))
        assert isinstance(
            (await collect(await chat.start(world.conversation, USER, refused, "second", TOKEN)))[-1],
            Completed,
        )

    run(scenario)


def test_only_what_the_llm_answers_is_counted(run: Run) -> None:
    async def scenario(world: World) -> None:
        quota = CountingQuota(2)
        chat = world.chat(ScriptedModel(replies=[RuntimeError(), "answer"]), quota=quota)
        request = uuid4()
        for _ in range(3):  # fails, is retried, is read again
            await collect(await chat.start(world.conversation, USER, request, "hi", TOKEN))
        assert quota.places == 0
        with pytest.raises(ConversationNotFoundError):
            await chat.start(uuid4(), USER, uuid4(), "hi", TOKEN)

    run(scenario)
