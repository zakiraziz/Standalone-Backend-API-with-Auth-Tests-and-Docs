import json
import logging
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler

try:
    import sentry_sdk
except ImportError:
    sentry_sdk = None  # type: ignore[assignment]

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from z2.config import settings
from z2.database import create_all_tables, dispose_database, init_database
from z2.metrics import init_metrics, metrics_endpoint
from z2.middleware import (
    RateLimitMiddleware,
    RequestIDMiddleware,
    RequestLoggingMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)
from z2.routes import auth_routes, notes


def init_sentry() -> None:
    """Initialize Sentry error tracking if a DSN is configured."""
    if settings.sentry_dsn and sentry_sdk is not None:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.app_env,
            traces_sample_rate=0.1,
            send_default_pii=False,
        )
        logging.getLogger(__name__).info("Sentry error tracking initialized")


def setup_logging() -> None:
    """Configure structured logging with a JSON formatter and console/file handlers."""
    class JsonFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            log_data = {
                "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            if hasattr(record, "log_data"):
                log_data.update(record.log_data)
            if record.exc_info:
                log_data["exc_info"] = self.formatException(record.exc_info)
            return json.dumps(log_data)

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.log_level.upper())

    # Remove existing handlers to avoid duplicates on reload
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(JsonFormatter())
    root_logger.addHandler(console_handler)

    if not settings.is_production:
        try:
            file_handler = RotatingFileHandler(
                "z2.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(JsonFormatter())
            root_logger.addHandler(file_handler)
        except OSError:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    init_sentry()
    init_metrics(enabled=settings.enable_metrics)
    logging.getLogger(__name__).info(
        "Starting Z2 API",
        extra={"log_data": {"env": settings.app_env, "metrics": settings.enable_metrics}},
    )
    init_database(settings.database_url)
    create_all_tables()
    yield
    dispose_database()
    logging.getLogger(__name__).info("Shutting down Z2 API")


def custom_openapi():
    """Generate a custom OpenAPI schema with enhanced documentation."""
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=settings.docs_title,
        version=settings.docs_version,
        description=settings.docs_description,
        routes=app.routes,
    )

    # Add server URL if configured
    if settings.api_base_url:
        openapi_schema["servers"] = [{"url": settings.api_base_url, "description": "Production API"}]

    # Add security scheme globally
    openapi_schema.setdefault("components", {})
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token as: Bearer <token>",
        }
    }

    # Apply security globally to all endpoints except /health, /ready, /docs
    openapi_schema["security"] = [{"BearerAuth": []}]

    # Enhanced tags
    openapi_schema["tags"] = [
        {"name": "Authentication", "description": "User registration and login endpoints"},
        {"name": "Notes", "description": "CRUD operations for notes (requires authentication)"},
        {"name": "Health", "description": "Service health and readiness probes"},
        {"name": "Monitoring", "description": "Prometheus metrics endpoint"},
        {"name": "Root", "description": "Root welcome endpoint"},
    ]

    # Add external docs
    openapi_schema["externalDocs"] = {
        "description": "Full API Documentation",
        "url": "/docs",
    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app = FastAPI(
    title=settings.docs_title,
    description=settings.docs_description,
    version=settings.docs_version,
    lifespan=lifespan,
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "Z2 API Team", "url": "https://github.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
)

# Custom OpenAPI schema generation
app.openapi = custom_openapi

# Middleware stack (order matters: outermost first)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    max_age=3600,
)

# CSRF protection is NOT enabled by default because this API uses JWT bearer
# tokens in the Authorization header, not cookies. CSRF attacks exploit
# browsers automatically sending cookies. Since auth is header-based,
# CSRF protection is not applicable. If cookie-based auth is added later,
# enable CSRFProtectionMiddleware.
# app.add_middleware(CSRFProtectionMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    RequestSizeLimitMiddleware,
    max_size_bytes=settings.max_request_size_bytes,
)
app.add_middleware(
    RateLimitMiddleware,
    calls=settings.rate_limit_calls,
    period=settings.rate_limit_period_seconds,
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logging.getLogger(__name__).exception(
        "Unhandled exception",
        extra={"log_data": {"path": request.url.path, "method": request.method, "request_id": request_id}},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "request_id": request_id},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.get(
    "/health",
    tags=["Health"],
    summary="Health check endpoint",
    description="Returns the health status of the API service. "
    "This endpoint is used by load balancers and orchestrators to verify the service is running. "
    "Does not require authentication.",
    responses={
        200: {
            "description": "API is healthy",
            "content": {
                "application/json": {
                    "example": {"status": "healthy", "version": "1.0.0"}
                }
            },
        }
    },
    include_in_schema=not settings.is_production,
)
def health_check():
    return {
        "status": "healthy",
        "version": app.version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get(
    "/ready",
    tags=["Health"],
    summary="Readiness check endpoint",
    description="Returns the readiness status of the API service, "
    "indicating it is ready to accept requests. Verifies database connectivity. "
    "Does not require authentication.",
    responses={
        200: {
            "description": "API is ready",
            "content": {
                "application/json": {
                    "example": {"status": "ready", "database": "connected"}
                }
            },
        },
        503: {
            "description": "API is not ready",
            "content": {
                "application/json": {
                    "example": {"status": "not_ready", "database": "disconnected"}
                }
            },
        },
    },
    include_in_schema=not settings.is_production,
)
def readiness_check():
    from sqlalchemy import text

    from z2.database import get_engine

    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception:
        logging.getLogger(__name__).exception("Database readiness check failed")
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "disconnected"},
        )


@app.get(
    "/metrics",
    tags=["Monitoring"],
    summary="Prometheus metrics endpoint",
    description="Exposes Prometheus-formatted metrics for monitoring and alerting. "
    "Contains request counts, durations, in-progress requests, and database query metrics. "
    "Does not require authentication.",
    include_in_schema=not settings.is_production,
)
async def get_metrics():
    return metrics_endpoint()


# Include routers
app.include_router(auth_routes.router)
app.include_router(notes.router)


@app.get(
    "/",
    tags=["Root"],
    summary="Root endpoint",
    description="Returns a welcome message and a link to the API documentation.",
    responses={200: {"description": "Welcome message"}},
)
def root():
    return {
        "message": "Z2 Notes API",
        "docs": "/docs",
        "version": app.version,
    }


# Serve frontend static files in production (must be last route)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        """Serve the SPA for all non-API routes."""
        # Don't interfere with API routes
        if full_path.startswith(("api/", "auth/", "notes/", "health", "ready", "metrics", "docs", "redoc", "openapi")):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        file_path = FRONTEND_DIST / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")
