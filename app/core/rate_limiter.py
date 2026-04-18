import time
from app.db.redis import get_redis
from app.core.exceptions import PermissionDenied


async def check_rate_limit(user_id: str, action: str, limit: int, window_seconds: int):
    """
    Sliding window rate limiter using Redis sorted sets.
    Raises 403 if the user exceeds `limit` calls within `window_seconds`.
    """
    redis = await get_redis()
    key = f"rate:{action}:{user_id}"
    now = time.time()
    window_start = now - window_seconds

    pipe = redis.pipeline()
    pipe.zremrangebyscore(key, 0, window_start)       # Remove old entries
    pipe.zadd(key, {str(now): now})                   # Add current request
    pipe.zcard(key)                                    # Count requests in window
    pipe.expire(key, window_seconds)
    results = await pipe.execute()

    count = results[2]
    if count > limit:
        raise PermissionDenied(
            f"Rate limit exceeded for '{action}'. Max {limit} per {window_seconds // 3600}h."
        )
