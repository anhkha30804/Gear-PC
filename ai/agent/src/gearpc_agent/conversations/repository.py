"""SQL for conversations and for reading their turns. Every method is limited to the owner's data."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from psycopg import AsyncConnection
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool
from pydantic.dataclasses import dataclass as validated_dataclass

from gearpc_agent.context.builds import BuildCard
from gearpc_agent.context.offers import Offer
from gearpc_agent.context.products import ProductCard
from gearpc_agent.context.window import MAX_HISTORY_TURNS, CompletedTurn

_PRODUCTS = "coalesce(response_payload -> 'products', '[]') AS products"
_BUILDS = "coalesce(response_payload -> 'builds', '[]') AS builds"
_OFFERS = "coalesce(response_payload -> 'offers', '[]') AS offers"
TURN_COLUMNS = (
    f"id, turn_no, status, user_text, assistant_text, {_PRODUCTS}, {_BUILDS}, {_OFFERS},"
    " created_at, completed_at"
)
# A running turn whose lease ran out belongs to a process that is gone.
_ANSWERING = "status = 'running' AND lease_expires_at >= now()"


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


@validated_dataclass(frozen=True)
class Turn:
    id: UUID
    turn_no: int
    status: str
    user_text: str
    assistant_text: str | None
    products: list[ProductCard]
    builds: list[BuildCard]
    offers: list[Offer]
    created_at: datetime
    completed_at: datetime | None


class ConversationRepository:
    def __init__(self, pool: AsyncConnectionPool[AsyncConnection[Any]]) -> None:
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

    async def exists(self, conversation_id: UUID, user_id: UUID) -> bool:
        async with self._pool.connection() as connection:
            return await self._owns(connection, conversation_id, user_id)

    async def latest_turns(
        self, conversation_id: UUID, user_id: UUID, *, before_turn_no: int | None, limit: int
    ) -> list[Turn] | None:
        """Newest first. None when the user has no such conversation."""
        async with self._pool.connection() as connection:
            if not await self._owns(connection, conversation_id, user_id):
                return None
            async with connection.cursor(row_factory=class_row(Turn)) as cursor:
                await cursor.execute(
                    f"SELECT {TURN_COLUMNS}"  # noqa: S608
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
                f"SELECT t.turn_no, t.user_text, t.assistant_text, {_PRODUCTS}"  # noqa: S608
                " FROM conversation_turns t JOIN conversations c ON c.id = t.conversation_id"
                " WHERE c.id = %s AND c.user_id = %s AND t.status = 'completed' AND t.turn_no < %s"
                " ORDER BY t.turn_no DESC LIMIT %s",
                (conversation_id, user_id, turn_no, MAX_HISTORY_TURNS),
            )
            return (await cursor.fetchall())[::-1]

    async def is_answering(self, conversation_id: UUID) -> bool:
        async with self._pool.connection() as connection:
            found = await connection.execute(
                f"SELECT 1 FROM conversation_turns WHERE conversation_id = %s AND {_ANSWERING}",  # noqa: S608
                (conversation_id,),
            )
            return await found.fetchone() is not None

    async def delete(self, conversation_id: UUID, user_id: UUID) -> bool:
        """Deletes the conversation and its turns. False when there is none, or a turn is being answered."""
        async with self._pool.connection() as connection:
            deleted = await connection.execute(
                "DELETE FROM conversations WHERE id = %s AND user_id = %s AND NOT EXISTS ("  # noqa: S608
                " SELECT 1 FROM conversation_turns"
                f" WHERE conversation_id = conversations.id AND {_ANSWERING})",
                (conversation_id, user_id),
            )
            return deleted.rowcount == 1

    @staticmethod
    async def _owns(connection: AsyncConnection[Any], conversation_id: UUID, user_id: UUID) -> bool:
        found = await connection.execute(
            "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s", (conversation_id, user_id)
        )
        return await found.fetchone() is not None
