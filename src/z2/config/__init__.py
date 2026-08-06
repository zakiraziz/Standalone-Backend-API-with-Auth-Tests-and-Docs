from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = "sqlite:///./z2.db"

    # Security - no insecure defaults
    jwt_secret_key: str | None = Field(
        default=None,
        description="JWT signing secret. MUST be set via environment variable in production.",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    token_issuer: str = "z2-api"

    # CORS - restricted by default
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        description='Comma-separated list of allowed origins. e.g. "https://app.example.com,https://admin.example.com"',
    )

    # App behavior
    debug: bool = False
    app_env: Literal["development", "test", "production"] = "development"
    max_request_size_bytes: int = 10 * 1024 * 1024  # 10 MB

    # Rate limiting
    rate_limit_calls: int = 100
    rate_limit_period_seconds: int = 60

    # Logging / Error tracking
    log_level: str = "INFO"
    sentry_dsn: str | None = Field(
        default=None,
        description="Sentry DSN for error tracking. Optional; set in production for monitoring.",
    )

    # Database pooling
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800

    # Redis / Distributed cache
    redis_url: str | None = Field(
        default=None,
        description="Redis URL for distributed caching and Celery broker. e.g. redis://localhost:6379/0",
    )

    # Celery / Background jobs
    celery_broker_url: str | None = Field(
        default=None,
        description="Celery broker URL. Defaults to Redis URL if not set.",
    )
    celery_result_backend: str | None = Field(
        default=None,
        description="Celery result backend URL. Defaults to Redis URL if not set.",
    )

    # Monitoring / Metrics
    enable_metrics: bool = True
    prometheus_namespace: str = "z2_api"

    # Request tracing
    enable_request_tracing: bool = True
    request_id_header: str = "X-Request-ID"

    # API documentation
    docs_title: str = "Z2 Notes API"
    docs_description: str = (
        "A production-ready backend notes API with JWT authentication, "
        "input validation, database migrations, automated tests, security "
        "headers, rate limiting, and OpenAPI documentation."
    )
    docs_version: str = "1.0.0"
    api_base_url: str | None = Field(
        default=None,
        description="Public base URL of the API for OpenAPI servers. e.g. https://api.example.com",
    )

    @field_validator("jwt_secret_key", mode="before")
    @classmethod
    def validate_jwt_secret(cls, v: str | None) -> str | None:
        """Never allow the insecure placeholder in production."""
        insecure_values = {"change-me-in-production", "changeme", "secret", "default", ""}
        if v is not None and v.strip().lower() in insecure_values:
            raise ValueError(
                "JWT_SECRET_KEY must be a strong, unique secret. "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v) -> list[str]:
        """Parse CORS origins from env vars.

        Supports both comma-separated strings ("https://a.com,https://b.com")
        and JSON array strings ("[\"https://a.com\"]").
        """
        if v is None:
            return []
        if isinstance(v, str):
            stripped = v.strip()
            # Handle JSON array format like "[]" or '["https://a.com"]'
            if stripped.startswith("[") and stripped.endswith("]"):
                import json

                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        return [str(origin).strip() for origin in parsed if str(origin).strip()]
                except json.JSONDecodeError:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @model_validator(mode="after")
    def enforce_production_restrictions(self) -> "Settings":
        """Enforce security constraints in production."""
        if self.app_env == "production":
            if not self.jwt_secret_key:
                raise ValueError(
                    "JWT_SECRET_KEY environment variable is required in production."
                )
            if self.debug:
                raise ValueError("DEBUG must be false in production.")
            if not self.cors_origins:
                raise ValueError(
                    "CORS_ORIGINS must be set to your trusted frontend domains in production."
                )
        return self

    @property
    def allowed_hosts(self) -> list[str]:
        return self.cors_origins

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def effective_broker_url(self) -> str | None:
        """Celery broker URL; falls back to Redis URL."""
        if self.celery_broker_url:
            return self.celery_broker_url
        return self.redis_url

    @property
    def effective_result_backend(self) -> str | None:
        """Celery result backend URL; falls back to Redis URL."""
        if self.celery_result_backend:
            return self.celery_result_backend
        return self.redis_url


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()