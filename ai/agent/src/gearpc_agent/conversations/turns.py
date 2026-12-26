"""SQL for the life of a turn: started, then completed or failed. The rules hold across several processes."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from psycopg import AsyncConnection
from psycopg.rows import class_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from gearpc_agent.context.builds import BuildCard
from gearpc_agent.context.offers import Offer
from gearpc_agent.context.products import ProductCard
from gearpc_agent.conversations.errors import (
    ConversationBusyError,
    ConversationNotFoundError,
    RequestConflictError,
)
from gearpc_agent.conversations.repository import TURN_COLUMNS, Turn, TurnStatus
from gearpc_agent.limits import DEFAULT_LIMITS

MAX_TITLE_CHARS = 80


@dataclass(frozen=True)
class RunningTurn:
    id: UUID
    conversation_id: UUID
    turn_no: int
    attempt: int


@dataclass(frozen=True)
class _Previous:
    id: UUID
    turn_no: int
    attempt: int
    status: str
    user_text: str
    is_latest: bool


class TurnRepository:
    def __init__(
        self,
        pool: AsyncConnectionPool[AsyncConnection[Any]],
        lease_seconds: int = DEFAULT_LIMITS.lease_seconds,
    ) -> None:
        self._pool = pool
        self._lease_seconds = lease_seconds

    async def begin(
        self,
        conversation_id: UUID,
        user_id: UUID,
        request_id: UUID,
        user_text: str,
        admit: Callable[[], Awaitable[None]],
    ) -> RunningTurn | Turn:
        """A turn to answer now, or the finished turn when this request was already answered. `admit` is asked
        only when the LLM will be; what it raises leaves everything as it was."""
        async with self._pool.connection() as connection, connection.transaction():
            # 1. Lock the conversation, so two requests cannot both start a turn
            locked = await connection.execute(
                "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s FOR UPDATE",
                (conversation_id, user_id),
            )
            if await locked.fetchone() is None:
                raise ConversationNotFoundError

            # 2. The same request again: replay it, or retry it if it failed
            previous = await self._find_request(connection, conversation_id, request_id)
            if previous is not None:
                if previous.user_text != user_text:
                    raise RequestConflictError
                if previous.status == TurnStatus.COMPLETED:
                    return await self._read(connection, previous.id)
                if previous.status == TurnStatus.FAILED and previous.is_latest:
                    await admit()
                    return await self._retry(connection, conversation_id, previous)
                if previous.status == TurnStatus.RUNNING:
                    raise ConversationBusyError
                raise RequestConflictError

            # 3. A new request: only when nothing else is running
            running = await connection.execute(
                "SELECT 1 FROM conversation_turns WHERE conversation_id = %s AND status = 'running'",
                (conversation_id,),
            )
            if await running.fetchone() is not None:
                raise ConversationBusyError
            await admit()
            return await self._insert(connection, conversation_id, request_id, user_text)

    async def complete(
        self,
        turn: RunningTurn,
        answer: str,
        products: list[ProductCard],
        builds: list[BuildCard],
        offers: list[Offer],
    ) -> Turn | None:
        """None when this attempt no longer owns the turn; its answer is then dropped."""
        payload = {
            "products": [product.model_dump(mode="json") for product in products],
            "builds": [build.model_dump(mode="json") for build in builds],
            "offers": [offer.model_dump(mode="json") for offer in offers],
        }
        async with self._pool.connection() as connection, connection.transaction():
            updated = await connection.execute(
                "UPDATE conversation_turns"
                " SET status = 'completed', assistant_text = %s, response_payload = %s, completed_at = now()"
                " WHERE id = %s AND attempt = %s AND status = 'running'",
                (answer, Jsonb(payload), turn.id, turn.attempt),
            )
            if updated.rowcount == 0:
                return None
            await connection.execute(
                "UPDATE conversations SET updated_at = now() WHERE id = %s", (turn.conversation_id,)
            )
            return await self._read(connection, turn.id)

    async def fail(self, turn: RunningTurn) -> None:
        async with self._pool.connection() as connection:
            await connection.execute(
                "UPDATE conversation_turns SET status = 'failed'"
                " WHERE id = %s AND attempt = %s AND status = 'running'",
                (turn.id, turn.attempt),
            )

    async def find_abandoned(self, conversation_id: UUID, user_id: UUID) -> RunningTurn | None:
        """The turn left running by a process that is gone."""
        async with (
            self._pool.connection() as connection,
            connection.cursor(row_factory=class_row(RunningTurn)) as cursor,
        ):
            await cursor.execute(
                "SELECT t.id, t.conversation_id, t.turn_no, t.attempt"
                " FROM conversation_turns t JOIN conversations c ON c.id = t.conversation_id"
                " WHERE c.id = %s AND c.user_id = %s AND t.status = 'running' AND t.lease_expires_at < now()",
                (conversation_id, user_id),
            )
            return await cursor.fetchone()

    @staticmethod
    async def _find_request(
        connection: AsyncConnection[Any], conversation_id: UUID, request_id: UUID
    ) -> _Previous | None:
        async with connection.cursor(row_factory=class_row(_Previous)) as cursor:
            await cursor.execute(
                "SELECT id, turn_no, attempt, status, user_text, NOT EXISTS ("
                "   SELECT 1 FROM conversation_turns later"
                "   WHERE later.conversation_id = t.conversation_id AND later.turn_no > t.turn_no"
                " ) AS is_latest"
                " FROM conversation_turns t WHERE conversation_id = %s AND request_id = %s",
                (conversation_id, request_id),
            )
            return await cursor.fetchone()

    @staticmethod
    async def _read(connection: AsyncConnection[Any], turn_id: UUID) -> Turn:
        async with connection.cursor(row_factory=class_row(Turn)) as cursor:
            await cursor.execute(f"SELECT {TURN_COLUMNS} FROM conversation_turns WHERE id = %s", (turn_id,))  # noqa: S608
            return (await cursor.fetchall())[0]

    async def _retry(
        self, connection: AsyncConnection[Any], conversation_id: UUID, turn: _Previous
    ) -> RunningTurn:
        attempt = turn.attempt + 1
        await connection.execute(
            "UPDATE conversation_turns SET status = 'running', attempt = %s,"
            " lease_expires_at = now() + make_interval(secs => %s) WHERE id = %s",
            (attempt, self._lease_seconds, turn.id),
        )
        return RunningTurn(turn.id, conversation_id, turn.turn_no, attempt)

    async def _insert(
        self, connection: AsyncConnection[Any], conversation_id: UUID, request_id: UUID, user_text: str
    ) -> RunningTurn:
        # The first message names the conversation in the user's list.
        await connection.execute(
            "UPDATE conversations SET updated_at = now(), title = coalesce(title, %s) WHERE id = %s",
            (" ".join(user_text.split())[:MAX_TITLE_CHARS], conversation_id),
        )
        async with connection.cursor(row_factory=class_row(RunningTurn)) as cursor:
            await cursor.execute(
                "INSERT INTO conversation_turns"
                " (id, conversation_id, request_id, turn_no, status, user_text, lease_expires_at)"
                " SELECT %(id)s, %(conversation_id)s, %(request_id)s,"
                " coalesce(max(turn_no), 0) + 1, 'running',"
                " %(user_text)s, now() + make_interval(secs => %(lease)s)"
                " FROM conversation_turns WHERE conversation_id = %(conversation_id)s"
                " RETURNING id, conversation_id, turn_no, attempt",
                {
                    "id": uuid4(),
                    "conversation_id": conversation_id,
                    "request_id": request_id,
                    "user_text": user_text,
                    "lease": self._lease_seconds,
                },
            )
            return (await cursor.fetchall())[0]
