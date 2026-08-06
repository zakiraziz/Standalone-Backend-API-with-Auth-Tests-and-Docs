"""Prometheus metrics instrumentation for production monitoring.

Exposes a ``/metrics`` endpoint (via the app router) with standard
request/response metrics, database metrics, and custom business metrics.
Metrics are disabled when ``enable_metrics=False`` (useful for tests).
"""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

try:
    from prometheus_client import (
        CONTENT_TYPE_LATEST,
        Counter,
        Gauge,
        Histogram,
        generate_latest,
    )
    from prometheus_client import REGISTRY as _registry
except ImportError:
    logger.warning("prometheus_client not installed. Metrics disabled.")
    _registry = None

# Metric definitions
REQUEST_COUNT = None
REQUEST_DURATION = None
REQUEST_IN_PROGRESS = None
DB_QUERY_DURATION = None
DB_POOL_SIZE = None

_enabled = False


def init_metrics(enabled: bool = True) -> None:
    """Initialize Prometheus metrics. Idempotent."""
    global REQUEST_COUNT, REQUEST_DURATION, REQUEST_IN_PROGRESS, _enabled
    global DB_QUERY_DURATION, DB_POOL_SIZE

    if not enabled or _registry is None:
        _enabled = False
        return

    if REQUEST_COUNT is not None:
        _enabled = True
        return  # Already initialized

    REQUEST_COUNT = Counter(
        "z2_http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
    )
    REQUEST_DURATION = Histogram(
        "z2_http_request_duration_seconds",
        "HTTP request duration in seconds",
        ["method", "endpoint"],
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
    )
    REQUEST_IN_PROGRESS = Gauge(
        "z2_http_requests_in_progress",
        "HTTP requests currently in progress",
        ["method", "endpoint"],
    )
    DB_QUERY_DURATION = Histogram(
        "z2_db_query_duration_seconds",
        "Database query duration in seconds",
        ["operation"],
        buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
    )
    DB_POOL_SIZE = Gauge(
        "z2_db_pool_size",
        "Current database pool size",
    )

    _enabled = True
    logger.info("Prometheus metrics initialized")


def metrics_available() -> bool:
    """Whether metrics are enabled and active."""
    return _enabled and _registry is not None


def metrics_endpoint():
    """ASGI endpoint handler for GET /metrics."""
    if not metrics_available():
        from fastapi.responses import PlainTextResponse

        return PlainTextResponse("# Metrics disabled", status_code=503)

    from fastapi.responses import Response

    return Response(
        content=generate_latest(_registry),
        media_type=CONTENT_TYPE_LATEST,
    )


@asynccontextmanager
async def track_request_metrics(method: str, endpoint: str) -> AsyncIterator[None]:
    """Context manager for tracking request duration and in-progress gauge."""
    if not metrics_available() or REQUEST_COUNT is None:
        yield
        return

    REQUEST_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()
    start = time.perf_counter()
    try:
        yield
    finally:
        duration = time.perf_counter() - start
        REQUEST_IN_PROGRESS.labels(method=method, endpoint=endpoint).dec()
        REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)


def observe_db_query(operation: str, duration: float) -> None:
    """Record a database query duration."""
    if metrics_available() and DB_QUERY_DURATION is not None:
        DB_QUERY_DURATION.labels(operation=operation).observe(duration)


def inc_request(method: str, endpoint: str, status: int) -> None:
    """Increment the HTTP request counter."""
    if metrics_available() and REQUEST_COUNT is not None:
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=str(status)).inc()


def set_db_pool_size(size: int) -> None:
    """Update the DB pool size gauge."""
    if metrics_available() and DB_POOL_SIZE is not None:
        DB_POOL_SIZE.set(size)