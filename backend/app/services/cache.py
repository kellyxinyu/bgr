import hashlib
import json

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()
_redis: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(settings.redis_url, decode_responses=True)
    return _redis


def _cache_key(question: str, version_id: int | None, game_id: int | None) -> str:
    raw = f"{question.strip().lower()}|v={version_id}|g={game_id}"
    return f"bgra:query:{hashlib.sha256(raw.encode()).hexdigest()}"


async def get_cached_answer(
    question: str, version_id: int | None = None, game_id: int | None = None
) -> dict | None:
    r = await get_redis()
    key = _cache_key(question, version_id, game_id)
    cached = await r.get(key)
    if cached:
        return json.loads(cached)
    return None


async def set_cached_answer(
    question: str,
    answer: dict,
    version_id: int | None = None,
    game_id: int | None = None,
) -> None:
    r = await get_redis()
    key = _cache_key(question, version_id, game_id)
    await r.set(key, json.dumps(answer), ex=settings.cache_ttl_seconds)
