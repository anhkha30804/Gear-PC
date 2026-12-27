"""Answers a turn. The work runs on its own, so a client that disconnects still finds the answer saved."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, cast
from uuid import UUID

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk
from langchain_core.messages.ai import UsageMetadata, add_usage
from pydantic import SecretStr

from gearpc_agent.context.builds import ActiveBuild, BuildCard
from gearpc_agent.context.offers import Offer
from gearpc_agent.context.products import ProductCard
from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.context.requirements import Requirements
from gearpc_agent.conversations.errors import ChatUnavailableError
from gearpc_agent.conversations.quota import TurnQuota
from gearpc_agent.conversations.repository import ConversationRepository, Turn
from gearpc_agent.conversations.turns import RunningTurn, TurnRepository
from gearpc_agent.graph.builder import AgentGraph, thread_config
from gearpc_agent.graph.state import AgentState, TurnContext, new_turn
from gearpc_agent.limits import DEFAULT_LIMITS, Limits
from gearpc_agent.llm.rotation import ModelBusyError
from gearpc_agent.prompts import system_prompt
from gearpc_agent.tools.gateway import ToolGateway

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Started:
    turn_id: UUID
    turn_no: int


@dataclass(frozen=True)
class Delta:
    """A piece of the answer, for display only. The text in `Completed` is the final one."""

    text: str


@dataclass(frozen=True)
class Searching:
    """The assistant is looking something up. Text streamed before this is not part of the answer."""


@dataclass(frozen=True)
class Completed:
    turn: Turn


@dataclass(frozen=True)
class Failed:
    """Sending the same request again retries the turn."""

    # The model takes no more requests for now; nothing is broken.
    busy: bool = False


type ChatEvent = Started | Searching | Delta | Completed | Failed
# None marks the end of the stream.
type EventQueue = asyncio.Queue[ChatEvent | None]


class ChatService:
    def __init__(
        self,
        conversations: ConversationRepository,
        turns: TurnRepository,
        graph: AgentGraph,
        tools: ToolGateway,
        model: BaseChatModel | None,
        quota: TurnQuota,
        evidence_mode: Literal["log", "enforce"] = "enforce",
        limits: Limits = DEFAULT_LIMITS,
    ) -> None:
        self._conversations = conversations
        self._turns = turns
        self._graph = graph
        self._tools = tools
        self._model = model
        self._quota = quota
        self._evidence_mode = evidence_mode
        self._limits = limits
        # asyncio keeps only weak references to tasks; without this set a running turn could vanish.
        self._tasks: set[asyncio.Task[None]] = set()

    async def start(
        self,
        conversation_id: UUID,
        user_id: UUID,
        request_id: UUID,
        user_text: str,
        access_token: SecretStr,
    ) -> AsyncIterator[ChatEvent]:
        """Starts the turn and returns its events. Refusals are raised here, before the stream. The token is
        the user's own; it is only kept while the turn runs."""
        if self._model is None:
            raise ChatUnavailableError
        await self.recover(conversation_id, user_id)
        turn = await self._turns.begin(
            conversation_id, user_id, request_id, user_text, lambda: self._quota.take(user_id)
        )
        events: EventQueue = asyncio.Queue()
        events.put_nowait(Started(turn.id, turn.turn_no))
        if isinstance(turn, Turn):
            events.put_nowait(Completed(turn))
            events.put_nowait(None)
        else:
            task = asyncio.create_task(self._run(turn, user_id, user_text, self._model, events, access_token))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        return _read(events)

    async def recover(self, conversation_id: UUID, user_id: UUID) -> None:
        """Settles a turn whose process died: keeps the answer if the graph saved it, else fails it."""
        turn = await self._turns.find_abandoned(conversation_id, user_id)
        if turn is None:
            return
        state = (await self._graph.aget_state(thread_config(conversation_id))).values
        answer = state.get("answer") if state.get("turn_id") == str(turn.id) else None
        logger.warning("Recovered turn %s: %s", turn.id, "answer kept" if answer else "failed")
        if answer:
            products = [ProductCard.model_validate(product) for product in state.get("products", [])]
            builds = [BuildCard.model_validate(build) for build in state.get("builds", [])]
            offers = [Offer.model_validate(offer) for offer in state.get("offers", [])]
            await self._turns.complete(turn, answer, products, builds, offers)
        else:
            await self._turns.fail(turn)

    async def close(self) -> None:
        """Stops the turns still running and marks them failed."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _run(
        self,
        turn: RunningTurn,
        user_id: UUID,
        user_text: str,
        model: BaseChatModel,
        events: EventQueue,
        access_token: SecretStr,
    ) -> None:
        try:
            async with asyncio.timeout(self._limits.turn_timeout_seconds):
                state = await self._answer(turn, user_id, user_text, model, events, access_token)
            saved = await self._turns.complete(
                turn,
                state["answer"] or "",
                [ProductCard.model_validate(product) for product in state["products"]],
                [BuildCard.model_validate(build) for build in state.get("builds", [])],
                [Offer.model_validate(offer) for offer in state.get("offers", [])],
            )
            events.put_nowait(Completed(saved) if saved else Failed())
        except asyncio.CancelledError:
            await self._fail(turn, events)
            raise
        except ModelBusyError as exc:
            logger.warning("Turn %s refused: %s", turn.id, exc)
            await self._fail(turn, events, busy=True)
        except Exception:
            # Whatever went wrong, the turn must not stay running and the client must be told.
            logger.exception("Turn %s failed", turn.id)
            await self._fail(turn, events)
        finally:
            events.put_nowait(None)

    async def _answer(
        self,
        turn: RunningTurn,
        user_id: UUID,
        user_text: str,
        model: BaseChatModel,
        events: EventQueue,
        access_token: SecretStr,
    ) -> AgentState:
        history = await self._conversations.history_before(
            turn.conversation_id, user_id, turn.turn_no, limit=self._limits.history_turns
        )
        # They outlive the turns in `history`, and are saved by the graph itself.
        remembered = (await self._graph.aget_state(thread_config(turn.conversation_id))).values
        requirements = Requirements.model_validate(remembered.get("requirements", {}))
        active = remembered.get("active_build")
        prompt = build_prompt(
            system_prompt(),
            history,
            user_text,
            requirements,
            ActiveBuild.model_validate(active) if active else None,
            limits=self._limits,
        )

        started_at = time.monotonic()
        first_token_after: float | None = None
        usage: UsageMetadata | None = None
        state = new_turn(str(turn.id))
        async for mode, payload in self._graph.astream(
            state,
            thread_config(turn.conversation_id),
            context=TurnContext(model, self._tools, prompt, access_token, self._evidence_mode, self._limits),
            stream_mode=["messages", "values", "custom"],
            # One checkpoint per turn: nothing in between is worth keeping, see AgentState.work.
            durability="exit",
        ):
            if mode == "values":
                state = cast(AgentState, payload)
                continue
            if mode == "custom":  # the graph looks something up, or has the answer corrected
                events.put_nowait(Searching())
                continue
            chunk = payload[0]
            if not isinstance(chunk, AIMessageChunk):
                continue
            usage = add_usage(usage, chunk.usage_metadata)
            if chunk.text:
                first_token_after = first_token_after or time.monotonic() - started_at
                events.put_nowait(Delta(chunk.text))

        # Sizes and times only: what the user and the assistant said stays out of the log.
        logger.info(
            "Turn %s answered: history_turns=%d estimated_input=%d tool_rounds=%d corrected=%s"
            " input=%s cached=%s output=%s thinking=%s first_token=%.1fs total=%.1fs",
            turn.id,
            prompt.history_turns,
            prompt.estimated_tokens,
            state["work"].tool_rounds,
            state["work"].sent_back is not None,
            usage["input_tokens"] if usage else None,
            usage.get("input_token_details", {}).get("cache_read", 0) if usage else None,
            usage["output_tokens"] if usage else None,
            usage.get("output_token_details", {}).get("reasoning", 0) if usage else None,
            first_token_after or 0,
            time.monotonic() - started_at,
        )
        return state

    async def _fail(self, turn: RunningTurn, events: EventQueue, *, busy: bool = False) -> None:
        try:
            await self._turns.fail(turn)
        except Exception:
            # The database is unreachable: `recover` settles the turn once its lease runs out.
            logger.exception("Turn %s could not be marked failed", turn.id)
        events.put_nowait(Failed(busy))


async def _read(events: EventQueue) -> AsyncIterator[ChatEvent]:
    while (event := await events.get()) is not None:
        yield event
