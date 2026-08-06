"""Tests for Prometheus metrics instrumentation."""

from z2.metrics import (
    inc_request,
    init_metrics,
    metrics_available,
    metrics_endpoint,
    observe_db_query,
    set_db_pool_size,
)


class TestMetricsInitialization:
    def test_metrics_not_available_without_prometheus(self):
        init_metrics(enabled=False)
        assert metrics_available() is False

    def test_metrics_available_when_enabled(self):
        import z2.metrics as metrics_module

        init_metrics(enabled=True)
        if metrics_available():
            assert metrics_module.REQUEST_COUNT is not None
            assert metrics_module.REQUEST_DURATION is not None
            assert metrics_module.REQUEST_IN_PROGRESS is not None
            assert metrics_module.DB_QUERY_DURATION is not None
            assert metrics_module.DB_POOL_SIZE is not None

    def test_metrics_endpoint_returns_response(self):
        from fastapi.responses import PlainTextResponse, Response

        result = metrics_endpoint()
        if isinstance(result, PlainTextResponse):
            assert result.status_code == 503
        elif isinstance(result, Response):
            assert result.status_code == 200

    def test_inc_request_noop_when_disabled(self):
        init_metrics(enabled=False)
        inc_request("GET", "/test", 200)

    def test_observe_db_query_noop_when_disabled(self):
        init_metrics(enabled=False)
        observe_db_query("select", 0.01)

    def test_set_db_pool_size_noop_when_disabled(self):
        init_metrics(enabled=False)
        set_db_pool_size(10)

    def test_init_metrics_idempotent(self):
        init_metrics(enabled=True)
        first_state = metrics_available()
        init_metrics(enabled=True)
        assert metrics_available() == first_state

    def test_metrics_available_initially(self):
        assert isinstance(metrics_available(), bool)
