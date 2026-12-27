"""How many requests a minute the whole shop sends to the model, over all customers and processes."""

import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from gearpc_agent import sliding_window
from gearpc_agent.llm.rotation import ModelBusyError

logger = logging.getLogger(__name__)

KEY = "ai-agent:llm-requests"
MINUTE = 60


class RequestLimit:
    def __init__(self, redis: Redis, per_minute: int, key: str = KEY) -> None:
        self._redis = redis
        self._per_minute = per_minute
        self._key = key

    async def take(self) -> None:
        """Counts one request, or refuses it at once: a queue would only make every customer wait."""
        try:
            wait = await sliding_window.take(self._redis, self._key, [(self._per_minute, MINUTE)])
        except RedisError as exc:
            # Signing in and counting messages depend on the same Redis, so this is rare.
            logger.warning("Requests to the model cannot be counted: %s", exc)
            raise ModelBusyError("requests cannot be counted") from exc
        if wait:
            logger.warning("More than %d requests a minute to the model: refused", self._per_minute)
            raise ModelBusyError("too many requests a minute")
