from collections.abc import Iterator
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import errors

TABLES = "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'"


@pytest.fixture
def db(alembic_config: Config) -> Iterator[psycopg.Connection]:
    command.upgrade(alembic_config, "head")
    with psycopg.connect(alembic_config.attributes["database_url"], autocommit=True) as connection:
        yield connection


def add_conversation(db: psycopg.Connection) -> UUID:
    conversation_id = uuid4()
    db.execute("INSERT INTO conversations (id, user_id) VALUES (%s, %s)", (conversation_id, uuid4()))
    return conversation_id


def add_turn(
    db: psycopg.Connection,
    conversation_id: UUID,
    turn_no: int,
    status: str = "failed",
    request_id: UUID | None = None,
) -> None:
    db.execute(
        "INSERT INTO conversation_turns"
        " (id, conversation_id, request_id, turn_no, status, user_text, lease_expires_at)"
        " VALUES (%s, %s, %s, %s, %s, 'hi', now())",
        (uuid4(), conversation_id, request_id or uuid4(), turn_no, status),
    )


def test_upgrade_then_downgrade_leaves_nothing(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")
    with psycopg.connect(alembic_config.attributes["database_url"], autocommit=True) as db:
        assert {row[0] for row in db.execute(TABLES)} == {"conversations", "conversation_turns"}
        command.downgrade(alembic_config, "base")
        assert db.execute(TABLES).fetchall() == []


def test_conc_01_only_one_running_turn_per_conversation(db: psycopg.Connection) -> None:
    first, second = add_conversation(db), add_conversation(db)
    add_turn(db, first, 1, "running")
    add_turn(db, second, 1, "running")
    with pytest.raises(errors.UniqueViolation, match="uq_turns_one_running"):
        add_turn(db, first, 2, "running")


def test_conc_02_request_id_is_unique_within_a_conversation(db: psycopg.Connection) -> None:
    first, second, request_id = add_conversation(db), add_conversation(db), uuid4()
    add_turn(db, first, 1, request_id=request_id)
    add_turn(db, second, 1, request_id=request_id)
    with pytest.raises(errors.UniqueViolation, match="uq_turns_request"):
        add_turn(db, first, 2, request_id=request_id)


def test_turn_number_is_unique_and_positive(db: psycopg.Connection) -> None:
    conversation_id = add_conversation(db)
    add_turn(db, conversation_id, 1)
    with pytest.raises(errors.UniqueViolation, match="uq_turns_turn_no"):
        add_turn(db, conversation_id, 1)
    with pytest.raises(errors.CheckViolation, match="ck_turns_turn_no"):
        add_turn(db, conversation_id, 0)


def test_completed_turn_needs_an_answer(db: psycopg.Connection) -> None:
    with pytest.raises(errors.CheckViolation, match="ck_turns_completed_has_answer"):
        add_turn(db, add_conversation(db), 1, "completed")


def test_deleting_a_conversation_deletes_its_turns(db: psycopg.Connection) -> None:
    conversation_id = add_conversation(db)
    add_turn(db, conversation_id, 1)
    db.execute("DELETE FROM conversations WHERE id = %s", (conversation_id,))
    assert db.execute("SELECT count(*) FROM conversation_turns").fetchone() == (0,)
