import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from gearpc_agent.config import Settings
from gearpc_agent.main import create_app


class Body(BaseModel):
    message: str


@pytest.fixture
def client() -> TestClient:
    app: FastAPI = create_app(Settings())

    @app.post("/echo")
    async def echo(body: Body) -> Body:
        return body

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret detail")

    return TestClient(app, raise_server_exceptions=False)


def test_unknown_path(client: TestClient) -> None:
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json() == {
        "data": None,
        "message": "NOT_FOUND",
        "errors": [{"field": None, "message": "Resource not found"}],
    }


def test_wrong_method_keeps_the_allow_header(client: TestClient) -> None:
    response = client.post("/health")
    assert (response.status_code, response.json()["message"]) == (405, "METHOD_NOT_ALLOWED")
    assert response.headers["allow"] == "GET"


def test_invalid_body_names_the_field(client: TestClient) -> None:
    response = client.post("/echo", json={})
    assert (response.status_code, response.json()["message"]) == (400, "VALIDATION_ERROR")
    assert response.json()["errors"] == [{"field": "message", "message": "Field required"}]


def test_unexpected_error_hides_its_detail(client: TestClient) -> None:
    response = client.get("/boom")
    assert (response.status_code, response.json()["message"]) == (500, "INTERNAL_ERROR")
    assert "secret detail" not in response.text
