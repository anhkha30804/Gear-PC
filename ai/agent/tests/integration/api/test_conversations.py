import asyncio
from collections.abc import Iterator
from typing import Annotated, Any
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi import Header
from fastapi.testclient import TestClient
from pydantic import SecretStr

from gearpc_agent.api.auth import current_user
from gearpc_agent.config import Settings
from gearpc_agent.main import create_app

URL = "/api/v1/conversations"


def user_from_header(x_user: Annotated[UUID, Header()]) -> UUID:
    return x_user


@pytest.fixture
def database_url(alembic_config: Config) -> str:
    command.upgrade(alembic_config, "head")
    return str(alembic_config.attributes["database_url"])


@pytest.fixture
def client(database_url: str) -> Iterator[TestClient]:
    app = create_app(Settings(database_url=SecretStr(database_url)))
    app.dependency_overrides[current_user] = user_from_header
    # Same loop as in production on Windows; see EVENT_LOOP in main.py.
    with TestClient(app, backend_options={"loop_factory": asyncio.SelectorEventLoop}) as client:
        yield client


def as_user(user_id: UUID) -> dict[str, str]:
    return {"X-User": str(user_id)}


def create(client: TestClient, user_id: UUID) -> str:
    response = client.post(URL, headers=as_user(user_id))
    assert response.status_code == 201
    return str(response.json()["data"]["id"])


def add_turns(database_url: str, conversation_id: str, count: int) -> None:
    with psycopg.connect(database_url) as db:
        for turn_no in range(1, count + 1):
            db.execute(
                "INSERT INTO conversation_turns"
                " (id, conversation_id, request_id, turn_no, status, user_text, assistant_text, completed_at)"
                " VALUES (%s, %s, %s, %s, 'completed', %s, %s, now())",
                (uuid4(), conversation_id, uuid4(), turn_no, f"user-{turn_no}", f"ai-{turn_no}"),
            )


def get_turns(
    client: TestClient, user_id: UUID, conversation_id: str, **params: Any
) -> tuple[list[int], bool]:
    response = client.get(f"{URL}/{conversation_id}/turns", headers=as_user(user_id), params=params)
    assert response.status_code == 200
    data = response.json()["data"]
    return [turn["turn_no"] for turn in data["items"]], data["has_more"]


def test_create_returns_an_untitled_conversation(client: TestClient) -> None:
    body = client.post(URL, headers=as_user(uuid4())).json()
    assert body["message"] == "SUCCESS"
    assert set(body["data"]) == {"id", "title", "created_at", "updated_at"}
    assert body["data"]["title"] is None


def test_list_pages_through_own_conversations_newest_first(client: TestClient) -> None:
    user_id = uuid4()
    created = [create(client, user_id) for _ in range(3)]
    create(client, uuid4())

    pages = [
        client.get(URL, headers=as_user(user_id), params={"page": page, "size": 2}).json()["data"]
        for page in range(2)
    ]

    assert [[item["id"] for item in page["items"]] for page in pages] == [
        [created[2], created[1]],
        [created[0]],
    ]
    assert [page["has_more"] for page in pages] == [True, False]


def test_turns_page_backwards_in_reading_order(client: TestClient, database_url: str) -> None:
    user_id = uuid4()
    conversation_id = create(client, user_id)
    assert get_turns(client, user_id, conversation_id) == ([], False)
    add_turns(database_url, conversation_id, 5)

    assert get_turns(client, user_id, conversation_id, size=2) == ([4, 5], True)
    assert get_turns(client, user_id, conversation_id, size=2, before_turn_no=4) == ([2, 3], True)
    assert get_turns(client, user_id, conversation_id, size=2, before_turn_no=2) == ([1], False)


def test_auth_01_another_user_cannot_read_or_delete(client: TestClient, database_url: str) -> None:
    owner, stranger = uuid4(), uuid4()
    conversation_id = create(client, owner)
    add_turns(database_url, conversation_id, 1)

    refused = [
        client.get(f"{URL}/{conversation_id}/turns", headers=as_user(stranger)),
        client.delete(f"{URL}/{conversation_id}", headers=as_user(stranger)),
        client.get(f"{URL}/{uuid4()}/turns", headers=as_user(stranger)),
    ]

    # Same answer as for an id that does not exist, so ids cannot be probed.
    assert [response.status_code for response in refused] == [404, 404, 404]
    assert len({response.text for response in refused}) == 1
    assert get_turns(client, owner, conversation_id) == ([1], False)


def test_auth_02_conversations_of_one_user_do_not_mix(client: TestClient, database_url: str) -> None:
    user_id = uuid4()
    first, second = create(client, user_id), create(client, user_id)
    add_turns(database_url, first, 2)
    assert get_turns(client, user_id, first) == ([1, 2], False)
    assert get_turns(client, user_id, second) == ([], False)


def test_delete_removes_the_conversation_and_its_checkpoints(client: TestClient, database_url: str) -> None:
    user_id = uuid4()
    conversation_id, other = create(client, user_id), create(client, uuid4())
    with psycopg.connect(database_url) as db:
        for thread_id in (conversation_id, other):
            db.execute(
                "INSERT INTO checkpoints (thread_id, checkpoint_id, checkpoint) VALUES (%s, '1', '{}')",
                (thread_id,),
            )

    # A stranger's attempt must not wipe the checkpoints either.
    assert client.delete(f"{URL}/{conversation_id}", headers=as_user(uuid4())).status_code == 404
    with psycopg.connect(database_url) as db:
        assert db.execute("SELECT count(*) FROM checkpoints").fetchone() == (2,)

    deleted = client.delete(f"{URL}/{conversation_id}", headers=as_user(user_id))
    assert (deleted.status_code, deleted.content) == (204, b"")
    assert client.delete(f"{URL}/{conversation_id}", headers=as_user(user_id)).status_code == 404
    assert client.get(URL, headers=as_user(user_id)).json()["data"]["items"] == []
    with psycopg.connect(database_url) as db:
        assert db.execute("SELECT thread_id FROM checkpoints").fetchall() == [(other,)]


@pytest.mark.parametrize("params", [{"size": 0}, {"size": 51}, {"page": -1}, {"page": 10_001}])
def test_page_limits(client: TestClient, params: dict[str, int]) -> None:
    response = client.get(URL, headers=as_user(uuid4()), params=params)
    assert (response.status_code, response.json()["message"]) == (400, "VALIDATION_ERROR")
