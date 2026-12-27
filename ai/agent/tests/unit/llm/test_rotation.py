"""The real Gemini client against a small HTTP server that answers each key as the test says."""

import asyncio
import json
import socket
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx2
import pytest
from fakes import ScriptedModel
from google.genai.errors import APIError
from langchain_core.messages import AIMessage, BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from gearpc_agent.llm import rotation
from gearpc_agent.llm.rotation import LONG_REST_SECONDS, ModelBusyError, RotatingChatModel, rest_seconds

type Answer = tuple[int, dict[str, Any]]

SAYS_HI: Answer = (
    200,
    {"candidates": [{"content": {"role": "model", "parts": [{"text": "hi"}]}, "finishReason": "STOP"}]},
)


def refusal(status: int, text: str = "", **details: Any) -> Answer:
    return status, {
        "error": {
            "code": status,
            "message": text,
            "status": "REFUSED",
            "details": [details] if details else [],
        }
    }


def quota(period: str) -> Answer:
    return refusal(429, violations=[{"quotaId": f"GenerateRequestsPer{period}PerProjectPerModel-FreeTier"}])


class Gemini:
    """Gives each key its answers in order, and repeats the last one."""

    def __init__(self) -> None:
        self.answers: dict[str, list[Answer]] = {}
        self.asked: list[str] = []
        self.tools: list[Any] = []
        gemini = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                pass

            def do_POST(self) -> None:
                key = self.headers["x-goog-api-key"]
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                gemini.asked.append(key)
                gemini.tools.append(body.get("tools"))
                answers = gemini.answers[key]
                status, reply = answers.pop(0) if len(answers) > 1 else answers[0]
                data = json.dumps(reply).encode()
                if status == 200:
                    data = b"data: " + data + b"\r\n\r\n"
                self.send_response(status)
                self.send_header("Content-Type", "text/event-stream" if status == 200 else "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def model(self, **answers: list[Answer]) -> RotatingChatModel:
        self.answers = answers
        return rotating([gemini_model(key, self.url) for key in answers])


def gemini_model(key: str, url: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model="gemini-test", api_key=SecretStr(key), base_url=url, max_retries=1)


async def allowed() -> None:
    pass


def rotating(models: list[Any], **changes: Any) -> RotatingChatModel:
    return RotatingChatModel(models=models, **{"before_request": allowed, **changes})


@pytest.fixture
def gemini(monkeypatch: pytest.MonkeyPatch) -> Iterator[Gemini]:
    monkeypatch.setattr(rotation, "RETRY_DELAY_SECONDS", -1)  # with the random part: no real wait
    gemini = Gemini()
    thread = threading.Thread(target=gemini.server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    yield gemini
    gemini.server.shutdown()
    gemini.server.server_close()


def ask(model: Any, times: int = 1) -> list[BaseMessage]:
    async def scenario() -> list[BaseMessage]:
        return [await model.ainvoke("hello") for _ in range(times)]

    return asyncio.run(scenario())


@pytest.mark.parametrize(
    "refused",
    [
        quota("Minute"),
        quota("Day"),
        refusal(400, "API key not valid", reason="API_KEY_INVALID"),
        refusal(401),
        refusal(402),
        refusal(403),
    ],
)
def test_the_next_key_answers_and_the_refused_one_rests(gemini: Gemini, refused: Answer) -> None:
    answers = ask(gemini.model(a=[refused], b=[SAYS_HI]), times=2)
    assert [answer.text for answer in answers] == ["hi", "hi"]
    # The refused key is asked once only: not again by the client, nor by the second question.
    assert gemini.asked == ["a", "b", "b"]


def test_the_first_key_is_used_again_after_its_rest(gemini: Gemini, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rotation, "MINUTE_REST_SECONDS", 0.05)
    model = gemini.model(a=[quota("Minute"), SAYS_HI], b=[SAYS_HI])
    ask(model)
    time.sleep(0.1)
    ask(model)
    assert gemini.asked == ["a", "b", "a"]


def test_no_key_left_is_busy_and_sends_nothing_more(gemini: Gemini) -> None:
    model = gemini.model(a=[quota("Minute")], b=[quota("Day")])
    for _ in range(2):
        with pytest.raises(ModelBusyError):
            ask(model)
    assert gemini.asked == ["a", "b"]


def test_a_failure_of_the_server_is_tried_again_with_the_same_key(gemini: Gemini) -> None:
    ask(gemini.model(a=[refusal(503), SAYS_HI], b=[SAYS_HI]))
    assert gemini.asked == ["a", "a"]
    with pytest.raises(APIError):
        ask(gemini.model(a=[refusal(503)], b=[SAYS_HI]))
    assert gemini.asked[2:] == ["a", "a"]


def test_a_malformed_request_is_not_repeated(gemini: Gemini) -> None:
    with pytest.raises(Exception, match="bad field"):
        ask(gemini.model(a=[refusal(400, "bad field")], b=[SAYS_HI]))
    assert gemini.asked == ["a"]


def test_no_connection_is_tried_again(gemini: Gemini) -> None:
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{unused.getsockname()[1]}"
    counted: list[int] = []

    async def count() -> None:
        counted.append(1)

    with pytest.raises(httpx2.ConnectError):
        ask(rotating([gemini_model("a", url)], before_request=count))
    assert len(counted) == 2


def test_tools_reach_every_key(gemini: Gemini) -> None:
    tool = {"name": "search", "description": "", "parameters": {"type": "object", "properties": {}}}
    ask(gemini.model(a=[quota("Minute")], b=[SAYS_HI]).bind_tools([tool], tool_choice="auto"))
    first, second = gemini.tools
    assert first == second
    assert first[0]["functionDeclarations"][0]["name"] == "search"


def test_the_limit_is_asked_before_each_request(gemini: Gemini) -> None:
    async def refuse() -> None:
        raise ModelBusyError

    model = gemini.model(a=[SAYS_HI])
    model.before_request = refuse
    with pytest.raises(ModelBusyError):
        ask(model)
    assert gemini.asked == []


def test_an_answer_that_broke_off_is_not_started_again() -> None:
    class BreaksOff(ScriptedModel):
        async def _astream(self, *args: Any, **kwargs: Any) -> Any:
            async for chunk in super()._astream(*args, **kwargs):
                yield chunk
            raise APIError(429, {"error": {}})

    other = ScriptedModel(replies=["other"])
    with pytest.raises(APIError):
        ask(rotating([BreaksOff(replies=["half an"]), other]))
    assert other.calls == []


def test_the_wait_google_asks_for_is_kept_when_it_is_longer() -> None:
    def rest(delay: str) -> float:
        return rest_seconds(APIError(429, {"error": {"details": [{"retryDelay": delay}]}}))

    assert (rest("41s"), rest("90.5s")) == (60, 90.5)
    assert rest_seconds(APIError(403, {"error": {}})) == LONG_REST_SECONDS
    assert rest_seconds(RuntimeError("PerDay 429")) == 0


def test_answers_are_ordinary_messages(gemini: Gemini) -> None:
    assert isinstance(ask(gemini.model(a=[SAYS_HI]))[0], AIMessage)
