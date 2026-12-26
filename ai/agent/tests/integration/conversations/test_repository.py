import asyncio
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg_pool import AsyncConnectionPool

from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.conversations.repository import ConversationRepository

USER = uuid4()
CONVERSATION = uuid4()


@pytest.fixture
def database_url(alembic_config: Config) -> str:
    """One conversation with 99 turns; number 95 failed."""
    command.upgrade(alembic_config, "head")
    url = str(alembic_config.attributes["database_url"])
    with psycopg.connect(url) as db:
        db.execute("INSERT INTO conversations (id, user_id) VALUES (%s, %s)", (CONVERSATION, USER))
        db.execute(
            "INSERT INTO conversation_turns"
            " (id, conversation_id, request_id, turn_no, status, user_text, assistant_text, completed_at)"
            " SELECT gen_random_uuid(), %s, gen_random_uuid(), no,"
            " CASE no WHEN 95 THEN 'failed' ELSE 'completed' END,"
            " 'user-' || no, 'ai-' || no, now() FROM generate_series(1, 99) no",
            (CONVERSATION,),
        )
    return url


def history(database_url: str, user_id: UUID, turn_no: int) -> list[CompletedTurn]:
    async def load() -> list[CompletedTurn]:
        async with AsyncConnectionPool(database_url, open=False) as pool:
            return await ConversationRepository(pool).history_before(CONVERSATION, user_id, turn_no, limit=9)

    # psycopg's async mode needs this loop on Windows; see EVENT_LOOP in main.py.
    return asyncio.run(load(), loop_factory=asyncio.SelectorEventLoop)


def test_ctx_04_turn_100_reads_nine_completed_turns(database_url: str) -> None:
    turns = history(database_url, USER, 100)
    assert [turn.turn_no for turn in turns] == [90, 91, 92, 93, 94, 96, 97, 98, 99]
    assert turns[-1] == CompletedTurn(99, "user-99", "ai-99")


def test_history_stops_before_the_given_turn(database_url: str) -> None:
    assert [turn.turn_no for turn in history(database_url, USER, 3)] == [1, 2]


def test_auth_01_history_of_another_user_is_empty(database_url: str) -> None:
    assert history(database_url, uuid4(), 100) == []
