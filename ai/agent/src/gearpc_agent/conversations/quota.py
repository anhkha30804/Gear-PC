"""How many messages a customer may send. Counted in Redis, so it holds across processes and restarts, and
deleting a conversation does not reset it."""

import logging
from uuid import UUID, uuid4

from redis.asyncio import Redis
from redis.exceptions import RedisError

from gearpc_agent.conversations.errors import ChatUnavailableError, TooManyTurnsError
from gearpc_agent.limits import Limits

logger = logging.getLogger(__name__)

KEY_PREFIX = "ai-agent:chat-turns:"
MINUTE = 60
DAY = 24 * 60 * 60

# One step, so that two requests at once cannot both take the last place. The key holds the time of every
# message of the last day; ARGV is a new member, then the limit and length in seconds of each window.
# Returns how many milliseconds to wait; 0 when the message is counted.
_TAKE = """
local time = redis.call('TIME')
local now = time[1] * 1000 + math.floor(time[2] / 1000)
local longest, wait = 0, 0
for i = 2, #ARGV, 2 do
  local limit, length = tonumber(ARGV[i]), ARGV[i + 1] * 1000
  longest = math.max(longest, length)
  local inside = redis.call('ZCOUNT', KEYS[1], '(' .. string.format('%.0f', now - length), '+inf')
  if inside >= limit then
    local blocking = redis.call('ZREVRANGE', KEYS[1], limit - 1, limit - 1, 'WITHSCORES')
    wait = math.max(wait, blocking[2] + length - now)
  end
end
if wait > 0 then return wait end
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', string.format('%.0f', now - longest))
redis.call('ZADD', KEYS[1], string.format('%.0f', now), ARGV[1])
redis.call('PEXPIRE', KEYS[1], longest)
return 0
"""


class TurnQuota:
    def __init__(self, redis: Redis, limits: Limits) -> None:
        self._redis = redis
        windows = ((limits.chat_turns_per_minute, MINUTE), (limits.chat_turns_per_day, DAY))
        self._windows = [number for limit, length in windows if limit for number in (limit, length)]

    async def take(self, user_id: UUID) -> None:
        """Counts one message, or refuses it."""
        if not self._windows:
            return
        try:
            wait = await self._redis.eval(_TAKE, 1, f"{KEY_PREFIX}{user_id}", str(uuid4()), *self._windows)
        except RedisError as exc:
            # Signing in depends on the same Redis, so nobody gets here when it is down for long.
            logger.warning("Messages cannot be counted: %s", exc)
            raise ChatUnavailableError from exc
        if wait:
            raise TooManyTurnsError(retry_after=-(-int(wait) // 1000))
