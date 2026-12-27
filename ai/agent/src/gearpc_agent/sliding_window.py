"""Counts events in Redis over sliding windows of time, so a limit holds across processes and restarts."""

from uuid import uuid4

from redis.asyncio import Redis

# One step, so that two requests at once cannot both take the last place. The key holds the time of every
# event of the longest window; ARGV is a new member, then the limit and length in seconds of each window.
# Returns how many milliseconds to wait; 0 when the event is counted.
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


async def take(redis: Redis, key: str, windows: list[tuple[int, int]]) -> int:
    """Counts one event under `key`, unless a window of (limit, seconds) is full. Returns the milliseconds
    until there is room; 0 means the event was counted."""
    numbers = [number for window in windows for number in window]
    return int(await redis.eval(_TAKE, 1, key, str(uuid4()), *numbers))
