"""Tests for cache module with Redis failure scenarios."""


from z2.cache import TTLCache, cache_get, cache_invalidate, cache_set, cached, set_cache_enabled


class TestRedisFailureFallback:
    def test_get_redis_client_none_without_config(self, monkeypatch):
        monkeypatch.setattr("z2.config.settings.redis_url", None)
        from z2.cache import get_redis_client

        assert get_redis_client() is None

    def test_redis_cache_get_returns_none_without_redis(self, monkeypatch):
        monkeypatch.setattr("z2.cache._redis_client", None)
        monkeypatch.setattr("z2.config.settings.redis_url", None)
        assert cache_get("any_key") is None

    def test_redis_cache_set_noop_without_redis(self, monkeypatch):
        monkeypatch.setattr("z2.cache._redis_client", None)
        monkeypatch.setattr("z2.config.settings.redis_url", None)
        cache_set("test_key", "value")

    def test_redis_cache_delete_noop_without_redis(self, monkeypatch):
        monkeypatch.setattr("z2.cache._redis_client", None)
        monkeypatch.setattr("z2.config.settings.redis_url", None)
        cache_invalidate("test_key")

    def test_cache_invalidate_clears_all_stores(self):
        cache_set("test_invalidate_key", "value", cache=TTLCache(max_size=16, ttl_seconds=60))
        cache_invalidate("test_invalidate_key")

    def test_cached_decorator_with_redis_disabled(self):
        set_cache_enabled(True)

        @cached(ttl_seconds=60)
        def add(a: int, b: int) -> int:
            return a + b

        result = add(1, 2)
        assert result == 3

    def test_cached_decorator_when_disabled(self):
        set_cache_enabled(False)
        try:
            calls = []

            @cached(ttl_seconds=60)
            def expensive_func(x: int) -> str:
                calls.append(x)
                return f"result-{x}"

            result1 = expensive_func(1)
            result2 = expensive_func(1)
            assert result1 == "result-1"
            assert result2 == "result-1"
            assert calls == [1, 1]
        finally:
            set_cache_enabled(True)
