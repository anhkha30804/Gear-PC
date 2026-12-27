import asyncio
import json
from collections.abc import Iterator
from typing import Annotated, Any
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fakes import TOKEN, ScriptedModel
from fastapi import Header
from fastapi.testclient import TestClient
from pydantic import SecretStr

from gearpc_agent.api.auth import access_token, current_user
from gearpc_agent.config import Settings
from gearpc_agent.llm.rotation import ModelBusyError
from gearpc_agent.main import create_app

URL = "/api/v1/conversations"
USER = {"X-User": str(uuid4())}


def user_from_header(x_user: Annotated[UUID, Header()]) -> UUID:
    return x_user


@pytest.fixture
def database_url(alembic_config: Config) -> str:
    command.upgrade(alembic_config, "head")
    return str(alembic_config.attributes["database_url"])


def make_client(
    database_url: str, key: str | None, *replies: str | Exception, turns_per_minute: int = 0
) -> TestClient:
    settings = Settings(
        database_url=SecretStr(database_url),
        llm_api_keys=[SecretStr(key)] if key else [],
        llm_base_url=None,
        chat_turns_per_minute=turns_per_minute,
        chat_turns_per_day=0,
    )
    app = create_app(settings, create_model=lambda *_: ScriptedModel(replies=list(replies)))
    app.dependency_overrides[current_user] = user_from_header
    app.dependency_overrides[access_token] = lambda: TOKEN
    return TestClient(app, backend_options={"loop_factory": asyncio.SelectorEventLoop})


@pytest.fixture
def client(database_url: str) -> Iterator[TestClient]:
    with make_client(database_url, "unused", "xin chào", RuntimeError("secret provider detail")) as client:
        yield client


def new_conversation(client: TestClient) -> str:
    return str(client.post(URL, headers=USER).json()["data"]["id"])


def send(client: TestClient, conversation_id: str, **body: Any) -> Any:
    body = {"request_id": str(uuid4()), "message": "hi", **body}
    return client.post(f"{URL}/{conversation_id}/chat", headers=USER, json=body)


def parse(text: str) -> list[tuple[str, dict[str, Any]]]:
    frames = [frame.split("\n") for frame in text.strip().split("\n\n")]
    return [(name.removeprefix("event: "), json.loads(data.removeprefix("data: "))) for name, data in frames]


def test_stream_format(client: TestClient) -> None:
    response = send(client, new_conversation(client))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse(response.text)
    assert [name for name, _ in events] == ["start", "delta", "delta", "completed"]
    assert all(set(body) == {"data", "message", "errors"} for _, body in events)
    assert events[0][1]["data"]["turn_no"] == 1
    assert events[1][1]["data"] == {"text": "xin "}
    assert events[-1][1]["data"]["assistant_text"] == "xin chào"
    assert events[-1][1]["data"]["products"] == []
    assert events[-1][1]["data"]["builds"] == []


def test_failure_is_an_event_without_internal_details(client: TestClient) -> None:
    conversation_id = new_conversation(client)
    send(client, conversation_id)
    response = send(client, conversation_id)
    name, body = parse(response.text)[-1]
    assert (name, body["data"], body["message"]) == ("error", None, "AI_RUN_FAILED")
    assert "secret" not in response.text


def test_a_busy_model_has_its_own_key(database_url: str) -> None:
    with make_client(database_url, "unused", ModelBusyError("internal reason"), "now it works") as client:
        conversation_id, request_id = new_conversation(client), str(uuid4())
        response = send(client, conversation_id, request_id=request_id)
        name, body = parse(response.text)[-1]
        assert (name, body["message"]) == ("error", "AI_SERVER_BUSY")
        assert "internal" not in response.text
        # The same message can be sent again.
        assert parse(send(client, conversation_id, request_id=request_id).text)[-1][0] == "completed"


@pytest.mark.parametrize("message", ["", "   ", "a" * 4_001, "a\x00b"])
def test_unusable_message_is_refused(client: TestClient, message: str) -> None:
    response = send(client, new_conversation(client), message=message)
    assert (response.status_code, response.json()["message"]) == (400, "VALIDATION_ERROR")
    assert response.json()["errors"][0]["field"] == "message"


def test_unknown_conversation(client: TestClient) -> None:
    response = send(client, str(uuid4()))
    assert (response.status_code, response.json()["message"]) == (404, "NOT_FOUND")


def test_busy_conversation_and_recovery_when_reading(client: TestClient, database_url: str) -> None:
    conversation_id = new_conversation(client)
    with psycopg.connect(database_url, autocommit=True) as db:
        db.execute(
            "INSERT INTO conversation_turns"
            " (id, conversation_id, request_id, turn_no, status, user_text, lease_expires_at)"
            " VALUES (%s, %s, %s, 1, 'running', 'hi', now() + interval '1 minute')",
            (uuid4(), conversation_id, uuid4()),
        )
        response = send(client, conversation_id)
        assert (response.status_code, response.json()["message"]) == (409, "AI_CONVERSATION_BUSY")
        assert client.delete(f"{URL}/{conversation_id}", headers=USER).status_code == 409

        def statuses() -> list[str]:
            turns = client.get(f"{URL}/{conversation_id}/turns", headers=USER).json()["data"]["items"]
            return [turn["status"] for turn in turns]

        assert statuses() == ["running"]
        db.execute("UPDATE conversation_turns SET lease_expires_at = now() - interval '1 second'")
        assert statuses() == ["failed"]


def test_missing_key_disables_only_the_chat(database_url: str) -> None:
    with make_client(database_url, None) as client:
        response = send(client, new_conversation(client))
    assert (response.status_code, response.json()["message"]) == (503, "SERVICE_UNAVAILABLE")


def test_too_many_messages_say_how_long_to_wait(database_url: str) -> None:
    with make_client(database_url, "unused", "one", turns_per_minute=1) as client:
        headers = {"X-User": str(uuid4())}
        conversation_id = client.post(URL, headers=headers).json()["data"]["id"]
        body = {"message": "hi"}
        for expected in (200, 429):
            response = client.post(
                f"{URL}/{conversation_id}/chat", headers=headers, json={**body, "request_id": str(uuid4())}
            )
            assert response.status_code == expected
        assert response.json()["message"] == "AI_RATE_LIMITED"
        assert response.json()["errors"][0]["field"] == "retry_after_seconds"
        assert 50 <= int(response.json()["errors"][0]["message"]) <= 60
        assert response.headers["retry-after"] == response.json()["errors"][0]["message"]
