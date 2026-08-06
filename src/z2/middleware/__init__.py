import logging
import secrets
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, ClassVar

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Adds a unique X-Request-ID header to every request and response.

    Preserves client-provided request IDs for distributed tracing correlation.
    """

    def __init__(self, app: Any, header_name: str = "X-Request-ID") -> None:
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request.headers.get(self.header_name) or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers[self.header_name] = request_id
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Limit the maximum allowed request body size."""

    def __init__(self, app: Any, max_size_bytes: int) -> None:
        super().__init__(app)
        self.max_size_bytes = max_size_bytes

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.method in {"POST", "PUT", "PATCH"}:
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    if int(content_length) > self.max_size_bytes:
                        return JSONResponse(
                            status_code=413,
                            content={"detail": "Request entity too large"},
                            headers={"Retry-After": "60"},
                        )
                except ValueError:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid Content-Length header"},
                    )

            body = await request.body()
            if len(body) > self.max_size_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request entity too large"},
                    headers={"Retry-After": "60"},
                )
            request._body = body
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory sliding window rate limiter keyed by client IP."""

    def __init__(self, app: Any, calls: int = 100, period: int = 60) -> None:
        super().__init__(app)
        self.calls = calls
        self.period = period
        self._requests: dict[str, list[float]] = {}
        self._cleanup_interval = 300  # seconds
        self._last_cleanup = datetime.now(timezone.utc).timestamp()

    def _cleanup(self) -> None:
        """Periodically purge stale entries to prevent unbounded memory growth."""
        now = datetime.now(timezone.utc).timestamp()
        if now - self._last_cleanup < self._cleanup_interval:
            return
        cutoff = now - self.period
        stale_keys = [k for k, v in self._requests.items() if not any(t > cutoff for t in v)]
        for key in stale_keys:
            del self._requests[key]
        self._last_cleanup = now

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        # Don't rate limit health/readiness endpoints
        if request.url.path in {"/health", "/ready"}:
            return await call_next(request)

        client_host = request.client.host if request.client else "unknown"
        now = datetime.now(timezone.utc).timestamp()
        window_start = now - self.period

        self._cleanup()

        if client_host not in self._requests:
            self._requests[client_host] = []
        self._requests[client_host] = [t for t in self._requests[client_host] if t > window_start]

        if len(self._requests[client_host]) >= self.calls:
            logger.warning("Rate limit exceeded for client %s", client_host)
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
                headers={
                    "Retry-After": str(self.period),
                    "X-RateLimit-Limit": str(self.calls),
                    "X-RateLimit-Remaining": "0",
                },
            )

        self._requests[client_host].append(now)

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        response.headers["X-RateLimit-Remaining"] = str(max(0, self.calls - len(self._requests[client_host])))
        return response


class CSRFProtectionMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection using double-submit cookie pattern.

    For API-only JWT bearer auth, CSRF is largely mitigated since tokens are
    sent via Authorization headers rather than cookies. This middleware adds
    defense-in-depth for any future cookie-based auth flows.
    """

    CSRF_COOKIE_NAME = "csrf_token"

    SAFE_METHODS: ClassVar[set[str]] = {"GET", "HEAD", "OPTIONS", "TRACE"}

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        # Only enforce on state-changing methods
        if request.method in self.SAFE_METHODS:
            return await call_next(request)

        # Bypass CSRF for auth endpoints using form data (OAuth2 password flow)
        if request.url.path in {"/auth/login", "/auth/register"}:
            return await call_next(request)

        sent_token = request.headers.get("X-CSRF-Token")
        cookie_token = request.cookies.get(self.CSRF_COOKIE_NAME)

        # If no CSRF cookie exists yet, generate and set one
        if cookie_token is None:
            cookie_token = secrets.token_urlsafe(32)
            response = await call_next(request)
            response.set_cookie(
                self.CSRF_COOKIE_NAME,
                cookie_token,
                httponly=False,  # JavaScript must read it for double-submit
                secure=True,
                samesite="strict",
                max_age=3600 * 24,
            )
            return response

        # Validate double-submit tokens match
        if not sent_token or not secrets.compare_digest(sent_token, cookie_token):
            logger.warning("CSRF validation failed for %s %s", request.method, request.url.path)
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF validation failed"},
            )

        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Structured request logging for observability."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start_time = datetime.now(timezone.utc)
        response = await call_next(request)
        duration_ms = round((datetime.now(timezone.utc) - start_time).total_seconds() * 1000, 2)

        log_data = {
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "client_host": request.client.host if request.client else "unknown",
            "request_id": getattr(request.state, "request_id", "unknown"),
        }

        if response.status_code >= 500:
            logger.error("Request failed", extra={"log_data": log_data})
        elif response.status_code >= 400:
            logger.warning("Request warning", extra={"log_data": log_data})
        else:
            logger.info("Request completed", extra={"log_data": log_data})

        return response