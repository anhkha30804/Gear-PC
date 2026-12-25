"""SQL for conversations and turns. Every method is limited to the owner's data."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from gearpc_agent.context.window import MAX_HISTORY_TURNS, CompletedTurn


class TurnStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    AWAITING_CONFIRMATION = "awaiting_confirmation"


@dataclass(frozen=True)
class Conversation:
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class Turn:
    id: UUID
    turn_no: int
    status: str
    user_text: str
    assistant_text: str | None
    created_at: datetime
    completed_at: datetime | None


class ConversationRepository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self._pool = pool

    async def create(self, user_id: UUID) -> Conversation:
        async with (
            self._pool.connection() as connection,
            connection.cursor(row_factory=class_row(Conversation)) as cursor,
        ):
            await cursor.execute(
                "INSERT INTO conversations (id, user_id) VALUES (%s, %s)"
                " RETURNING id, title, created_at, updated_at",
                (uuid4(), user_id),
            )
            return (await cursor.fetchall())[0]

    async def list_for_user(self, user_id: UUID, *, offset: int, limit: int) -> list[Conversation]:
        """Most recently updated first."""
        async with (
            self._pool.connection() as connection,
            connection.cursor(row_factory=class_row(Conversation)) as cursor,
        ):
            await cursor.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE user_id = %s"
                " ORDER BY updated_at DESC, id LIMIT %s OFFSET %s",
                (user_id, limit, offset),
            )
            return await cursor.fetchall()

    async def latest_turns(
        self, conversation_id: UUID, user_id: UUID, *, before_turn_no: int | None, limit: int
    ) -> list[Turn] | None:
        """Newest first. None when the user has no such conversation."""
        async with self._pool.connection() as connection:
            owned = await connection.execute(
                "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s", (conversation_id, user_id)
            )
            if await owned.fetchone() is None:
                return None
            async with connection.cursor(row_factory=class_row(Turn)) as cursor:
                await cursor.execute(
                    "SELECT id, turn_no, status, user_text, assistant_text, created_at, completed_at"
                    " FROM conversation_turns WHERE conversation_id = %(conversation_id)s"
                    " AND (%(before)s::bigint IS NULL OR turn_no < %(before)s)"
                    " ORDER BY turn_no DESC LIMIT %(limit)s",
                    {"conversation_id": conversation_id, "before": before_turn_no, "limit": limit},
                )
                return await cursor.fetchall()

    async def history_before(self, conversation_id: UUID, user_id: UUID, turn_no: int) -> list[CompletedTurn]:
        """The completed turns the prompt may use for `turn_no`, oldest first. Reads no more than it needs."""
        async with (
            self._pool.connection() as connection,
            connection.cursor(row_factory=class_row(CompletedTurn)) as cursor,
        ):
            await cursor.execute(
                "SELECT t.turn_no, t.user_text, t.assistant_text"
                " FROM conversation_turns t JOIN conversations c ON c.id = t.conversation_id"
                " WHERE c.id = %s AND c.user_id = %s AND t.status = 'completed' AND t.turn_no < %s"
                " ORDER BY t.turn_no DESC LIMIT %s",
                (conversation_id, user_id, turn_no, MAX_HISTORY_TURNS),
            )
            return (await cursor.fetchall())[::-1]

    async def delete(self, conversation_id: UUID, user_id: UUID) -> bool:
        """Deletes the conversation and its turns. False when the user has no such conversation."""
        async with self._pool.connection() as connection:
            deleted = await connection.execute(
                "DELETE FROM conversations WHERE id = %s AND user_id = %s", (conversation_id, user_id)
            )
            return deleted.rowcount == 1
