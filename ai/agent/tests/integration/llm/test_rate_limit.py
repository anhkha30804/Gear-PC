"""Uses the configured Redis, under a key of its own."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

import pytest
from redis.asyncio import Redis

from gearpc_agent.config import Settings
from gearpc_agent.llm.rate_limit import RequestLimit
from gearpc_agent.llm.rotation import ModelBusyError


def run(scenario: Callable[[Redis, str], Awaitable[None]]) -> None:
    async def with_redis() -> None:
        key = f"ai-agent:test:{uuid4()}"
        async with Redis.from_url(Settings().redis_url.get_secret_value(), decode_responses=True) as redis:
            try:
                await scenario(redis, key)
            finally:
                await redis.delete(key)

    asyncio.run(with_redis(), loop_factory=asyncio.SelectorEventLoop)


def test_at_most_20_requests_a_minute_over_all_processes() -> None:
    async def scenario(redis: Redis, key: str) -> None:
        processes = [RequestLimit(redis, 20, key) for _ in range(2)]
        results = await asyncio.gather(
            *(processes[number % 2].take() for number in range(50)), return_exceptions=True
        )
        assert results.count(None) == 20
        assert sum(isinstance(result, ModelBusyError) for result in results) == 30

        for member in await redis.zrange(key, 0, -1):  # as if a minute had passed
            await redis.zincrby(key, -60_000, str(member))
        await processes[0].take()

    run(scenario)


def test_an_unreachable_redis_is_busy() -> None:
    with pytest.raises(ModelBusyError):
        asyncio.run(RequestLimit(Redis(port=1), 20).take())
