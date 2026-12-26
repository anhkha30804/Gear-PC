"""Uses the configured Redis, under the keys of customers who do not exist."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from redis.asyncio import Redis

from gearpc_agent.config import Settings
from gearpc_agent.conversations.errors import ChatUnavailableError, TooManyTurnsError
from gearpc_agent.conversations.quota import DAY, KEY_PREFIX, MINUTE, TurnQuota
from gearpc_agent.limits import Limits


def quota(redis: Redis, minute: int, day: int) -> TurnQuota:
    return TurnQuota(redis, Limits(chat_turns_per_minute=minute, chat_turns_per_day=day))


def run(scenario: Callable[[Redis, UUID], Awaitable[None]]) -> None:
    async def with_redis() -> None:
        user = uuid4()
        async with Redis.from_url(Settings().redis_url.get_secret_value(), decode_responses=True) as redis:
            try:
                await scenario(redis, user)
            finally:
                await redis.delete(f"{KEY_PREFIX}{user}")

    asyncio.run(with_redis(), loop_factory=asyncio.SelectorEventLoop)


async def age(redis: Redis, user: UUID, seconds: int) -> None:
    """Moves every message so far into the past."""
    for member in await redis.zrange(f"{KEY_PREFIX}{user}", 0, -1):
        await redis.zincrby(f"{KEY_PREFIX}{user}", -seconds * 1000, str(member))


async def refused(limit: TurnQuota, user: UUID) -> int:
    with pytest.raises(TooManyTurnsError) as refusal:
        await limit.take(user)
    return refusal.value.retry_after


def test_a_minute_has_a_limit_of_its_own_for_each_customer() -> None:
    async def scenario(redis: Redis, user: UUID) -> None:
        limit = quota(redis, 2, 100)
        await limit.take(user)
        await age(redis, user, 20)
        await limit.take(user)
        assert 35 <= await refused(limit, user) <= 40  # until the first one is a minute old
        await quota(redis, 2, 100).take(other := uuid4())
        await redis.delete(f"{KEY_PREFIX}{other}")

        await age(redis, user, 41)
        await limit.take(user)

    run(scenario)


def test_a_day_has_a_limit() -> None:
    async def scenario(redis: Redis, user: UUID) -> None:
        limit = quota(redis, 100, 2)
        await limit.take(user)
        await limit.take(user)
        await age(redis, user, 3600)
        assert DAY - 3600 - 5 <= await refused(limit, user) <= DAY - 3600
        await age(redis, user, DAY)
        await limit.take(user)
        assert await redis.zcard(f"{KEY_PREFIX}{user}") == 1  # the old ones are gone

    run(scenario)


def test_a_refused_message_is_not_counted() -> None:
    async def scenario(redis: Redis, user: UUID) -> None:
        limit = quota(redis, 1, 0)
        await limit.take(user)
        for _ in range(3):
            assert await refused(limit, user) <= MINUTE
        await age(redis, user, MINUTE)
        await limit.take(user)

    run(scenario)


def test_messages_at_the_same_time_cannot_share_the_last_place() -> None:
    async def scenario(redis: Redis, user: UUID) -> None:
        limit = quota(redis, 3, 100)
        results = await asyncio.gather(*(limit.take(user) for _ in range(10)), return_exceptions=True)
        assert results.count(None) == 3

    run(scenario)


def test_zero_means_no_limit_and_needs_no_redis() -> None:
    asyncio.run(quota(Redis(port=1), 0, 0).take(uuid4()))


def test_an_unreachable_redis_refuses() -> None:
    with pytest.raises(ChatUnavailableError):
        asyncio.run(quota(Redis(port=1), 1, 1).take(uuid4()))
