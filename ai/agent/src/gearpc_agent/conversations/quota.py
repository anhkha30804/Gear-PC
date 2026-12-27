"""How many messages a customer may send. Counted in Redis, so it holds across processes and restarts, and
deleting a conversation does not reset it."""

import logging
from uuid import UUID

from redis.asyncio import Redis
from redis.exceptions import RedisError

from gearpc_agent import sliding_window
from gearpc_agent.conversations.errors import ChatUnavailableError, TooManyTurnsError
from gearpc_agent.limits import Limits

logger = logging.getLogger(__name__)

KEY_PREFIX = "ai-agent:chat-turns:"
MINUTE = 60
DAY = 24 * 60 * 60


class TurnQuota:
    def __init__(self, redis: Redis, limits: Limits) -> None:
        self._redis = redis
        windows = ((limits.chat_turns_per_minute, MINUTE), (limits.chat_turns_per_day, DAY))
        self._windows = [window for window in windows if window[0]]

    async def take(self, user_id: UUID) -> None:
        """Counts one message, or refuses it."""
        if not self._windows:
            return
        try:
            wait = await sliding_window.take(self._redis, f"{KEY_PREFIX}{user_id}", self._windows)
        except RedisError as exc:
            # Signing in depends on the same Redis, so nobody gets here when it is down for long.
            logger.warning("Messages cannot be counted: %s", exc)
            raise ChatUnavailableError from exc
        if wait:
            raise TooManyTurnsError(retry_after=-(-wait // 1000))
