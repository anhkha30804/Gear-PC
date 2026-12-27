"""One chat model made of several, one for each API key. When Gemini refuses a key, the next one is used."""

import asyncio
import logging
import random
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import httpx2
from google.genai.errors import APIError
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.chat_models import agenerate_from_stream
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_core.runnables import Runnable, RunnableBinding
from pydantic import PrivateAttr

logger = logging.getLogger(__name__)

# Google's window is a minute. Its own `retryDelay` was measured to be too short, so never less than this.
MINUTE_REST_SECONDS = 60
# The daily quota is used up, or the key is wrong or blocked: looked at again now and then.
LONG_REST_SECONDS = 600

# Not paid, not valid, not allowed.
KEY_REFUSED = {401, 402, 403}
TRANSIENT = {408, 500, 502, 503, 504, 529}
RETRY_DELAY_SECONDS = 1


class ModelBusyError(Exception):
    """No request may be sent now: every key is resting, or the shop sends as many as it may."""


class RotatingChatModel(BaseChatModel):
    """Always takes the first key that is not resting, rather than each in turn: Gemini's prompt cache, which
    makes most of the input cheap, belongs to the project of a key.

    All retrying happens here. The models must not retry on their own: they would repeat a refused request
    with the same key, and send more than `before_request` counts."""

    # One for each key, otherwise the same.
    models: list[BaseChatModel]
    # Awaited before every request; raises ModelBusyError to stop it.
    before_request: Callable[[], Awaitable[None]]
    # For a failure that has nothing to do with the key. Counts the first request.
    attempts: int = 2

    _rests_until: dict[int, float] = PrivateAttr(default_factory=dict)

    @property
    def _llm_type(self) -> str:
        return "rotating"

    def bind_tools(self, tools: Any, **kwargs: Any) -> Runnable[Any, Any]:
        bound = self.models[0].bind_tools(tools, **kwargs)
        if not isinstance(bound, RunnableBinding):
            raise TypeError("the model does not bind tools as arguments of a call")
        # The tools in the provider's own format; nothing in them depends on the key.
        return self.bind(**bound.kwargs)

    def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
        raise NotImplementedError("the agent only calls the model asynchronously")

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return await agenerate_from_stream(self._astream(messages, stop, run_manager, **kwargs))

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        failures = 0
        while True:
            index = self._first_rested()
            await self.before_request()
            answering = False
            try:
                async for chunk in self.models[index]._astream(messages, stop, run_manager, **kwargs):
                    answering = True
                    yield chunk
                return
            except Exception as exc:
                rest = rest_seconds(exc)
                if rest:
                    self._rests_until[index] = time.monotonic() + rest
                    # Never the key itself, only its place in the list.
                    logger.warning(
                        "API key %d of %d refused (%s): rests for %.0f s",
                        index + 1,
                        len(self.models),
                        _code(exc),
                        rest,
                    )
                if answering:
                    raise  # part of the answer is already on the customer's screen
                if rest:
                    continue
                failures += 1
                if failures >= self.attempts or not _is_transient(exc):
                    raise
                logger.warning("Request to the model failed (%s), trying again", type(exc).__name__)
            await asyncio.sleep(RETRY_DELAY_SECONDS + random.random())  # noqa: S311

    def _first_rested(self) -> int:
        now = time.monotonic()
        for index in range(len(self.models)):
            if self._rests_until.get(index, 0) <= now:
                return index
        raise ModelBusyError("every API key is resting")


def rest_seconds(exc: BaseException) -> float:
    """How long to leave a key alone after this failure; 0 when the key is not the reason."""
    code, text = _code(exc), str(exc)
    # A wrong key is a 400, like a malformed request.
    if code in KEY_REFUSED or (code == 400 and "API_KEY_INVALID" in text):
        return LONG_REST_SECONDS
    if code != 429:
        return 0
    if "PerDay" in text:  # in the name of the quota
        return LONG_REST_SECONDS
    asked = re.search(r"'retryDelay': '(\d+(?:\.\d+)?)s'", text)
    return max(MINUTE_REST_SECONDS, float(asked[1]) if asked else 0)


def _is_transient(exc: BaseException) -> bool:
    return _code(exc) in TRANSIENT or isinstance(exc, httpx2.TimeoutException | httpx2.ConnectError)


def _code(exc: BaseException) -> int | None:
    """The HTTP status. LangChain wraps some of Google's errors and keeps the original as the cause."""
    for error in (exc, exc.__cause__):
        if isinstance(error, APIError):
            return error.code
    return None
