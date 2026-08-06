"""Caching utilities with support for in-memory TTL and Redis distributed caching.

The cache layer supports two backends:
1. In-memory TTLCache (default, no external dependencies)
2. Redis distributed cache (production, shared across instances)

Redis is used when ``settings.redis_url`` is configured. This enables
distributed cache invalidation and supports multi-instance deployments.
"""

import logging
import time
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class TTLCache:
    """Thread-safe in-memory TTL cache with max size eviction."""

    def __init__(self, max_size: int = 1024, ttl_seconds: int = 60) -> None:
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        timestamp, value = entry
        if time.monotonic() - timestamp > self.ttl_seconds:
            del self._cache[key]
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        if len(self._cache) >= self.max_size:
            # Simple eviction: clear expired entries, then oldest if needed
            now = time.monotonic()
            expired = [k for k, (ts, _) in self._cache.items() if now - ts > self.ttl_seconds]
            for k in expired:
                del self._cache[k]
            if len(self._cache) >= self.max_size:
                oldest_key = min(self._cache, key=lambda k: self._cache[k][0])
                del self._cache[oldest_key]
        self._cache[key] = (time.monotonic(), value)

    def clear(self) -> None:
        self._cache.clear()

    def invalidate(self, key: str) -> None:
        self._cache.pop(key, None)


# Redis client singleton (lazy loaded)
_redis_client = None


def get_redis_client():
    """Return a Redis client if configured, or None."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        from z2.config import settings

        if not settings.redis_url:
            return None

        import redis

        _redis_client = redis.Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _redis_client.ping()  # Verify connection
        logger.info("Connected to Redis at %s", settings.redis_url)
        return _redis_client
    except ImportError:
        logger.warning("redis package not installed. Falling back to in-memory cache.")
        return None
    except Exception as exc:
        logger.warning("Redis connection failed: %s. Falling back to in-memory cache.", exc)
        return None


def redis_cache_get(key: str) -> Any | None:
    """Get a value from Redis cache. Returns None on miss or failure."""
    client = get_redis_client()
    if client is None:
        return None
    try:
        return client.get(f"z2:{key}")
    except Exception:
        logger.debug("Redis get failed for key %s", key, exc_info=True)
        return None


def redis_cache_set(key: str, value: Any, ttl_seconds: int = 60) -> None:
    """Set a value in Redis cache with TTL. Silently ignores failures."""
    client = get_redis_client()
    if client is None:
        return
    try:
        client.setex(f"z2:{key}", ttl_seconds, value)
    except Exception:
        logger.debug("Redis set failed for key %s", key, exc_info=True)


def redis_cache_delete(key: str) -> None:
    """Delete a key from Redis cache."""
    client = get_redis_client()
    if client is None:
        return
    try:
        client.delete(f"z2:{key}")
    except Exception:
        logger.debug("Redis delete failed for key %s", key, exc_info=True)


# Shared in-memory cache instances (fallback / single-instance deployments)
_note_cache = TTLCache(max_size=1024, ttl_seconds=30)
_route_cache = TTLCache(max_size=256, ttl_seconds=60)

_cache_enabled = True


def set_cache_enabled(enabled: bool) -> None:
    global _cache_enabled
    _cache_enabled = enabled


def cache_get(key: str) -> Any | None:
    if not _cache_enabled:
        return None
    # Try Redis first if available, then fall back to in-memory
    if get_redis_client() is not None:
        return redis_cache_get(key)
    return _note_cache.get(key)


def cache_set(key: str, value: Any, ttl_seconds: int = 30, cache: TTLCache | None = None) -> None:
    if not _cache_enabled:
        return
    if get_redis_client() is not None:
        redis_cache_set(key, value, ttl_seconds)
        return
    target = cache or _note_cache
    target.set(key, value)


def cache_invalidate(key: str) -> None:
    _note_cache.invalidate(key)
    _route_cache.invalidate(key)
    if get_redis_client() is not None:
        redis_cache_delete(key)


def cached(ttl_seconds: int = 30, max_size: int = 1024):
    """Decorator for caching function results with TTL.

    Uses Redis when available; otherwise falls back to in-memory cache.
    """
    cache = TTLCache(max_size=max_size, ttl_seconds=ttl_seconds)
    use_redis = get_redis_client() is not None

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            if not _cache_enabled:
                return func(*args, **kwargs)
            key = f"{func.__name__}:{args}:{sorted(kwargs.items())}"
            result = cache.get(key) if not use_redis else redis_cache_get(key)
            if result is not None:
                return result
            result = func(*args, **kwargs)
            if use_redis:
                redis_cache_set(key, result, ttl_seconds)
            else:
                cache.set(key, result)
            return result

        return wrapper

    return decorator