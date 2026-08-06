"""Tests for configuration validation and security constraints."""

import pytest

from z2.config import Settings


class TestConfigSecurity:
    def test_jwt_secret_key_rejects_insecure_value(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("JWT_SECRET_KEY", "change-me-in-production")
        monkeypatch.setenv("APP_ENV", "development")
        with pytest.raises(ValueError, match="JWT_SECRET_KEY must be a strong"):
            Settings()

    def test_jwt_secret_key_rejects_empty(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("JWT_SECRET_KEY", "")
        monkeypatch.setenv("APP_ENV", "development")
        with pytest.raises(ValueError, match="JWT_SECRET_KEY must be a strong"):
            Settings()

    def test_production_requires_jwt_secret(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
            Settings()

    def test_production_requires_cors_origins(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a-very-secure-random-secret-key-1234567890")
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        with pytest.raises(ValueError, match="CORS_ORIGINS"):
            Settings()

    def test_production_rejects_debug_true(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a-very-secure-random-secret-key-1234567890")
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
        monkeypatch.setenv("DEBUG", "true")
        with pytest.raises(ValueError, match="DEBUG must be false"):
            Settings()

    def test_production_accepts_secure_config(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a-very-secure-random-secret-key-1234567890")
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
        settings = Settings()
        assert settings.is_production is True
        assert settings.debug is False

    def test_development_allows_insecure_secret(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        settings = Settings()
        assert settings.is_production is False

    def test_cors_origins_parsed_from_comma_separated(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.setenv("CORS_ORIGINS", "https://a.com,https://b.com")
        settings = Settings()
        assert settings.cors_origins == ["https://a.com", "https://b.com"]

    def test_cors_origins_parsed_from_json_array(self, monkeypatch):
        import json

        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.setenv("CORS_ORIGINS", json.dumps(["https://a.com", "https://b.com"]))
        settings = Settings()
        assert settings.cors_origins == ["https://a.com", "https://b.com"]

    def test_cors_origins_empty_in_development(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        settings = Settings()
        assert settings.cors_origins == []

    def test_rate_limit_defaults(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        monkeypatch.delenv("RATE_LIMIT_CALLS", raising=False)
        monkeypatch.delenv("RATE_LIMIT_PERIOD_SECONDS", raising=False)
        settings = Settings()
        assert settings.rate_limit_calls == 100
        assert settings.rate_limit_period_seconds == 60

    def test_max_request_size_default(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        monkeypatch.delenv("RATE_LIMIT_CALLS", raising=False)
        monkeypatch.delenv("RATE_LIMIT_PERIOD_SECONDS", raising=False)
        settings = Settings()
        assert settings.max_request_size_bytes == 10 * 1024 * 1024

    def test_effective_broker_url_uses_redis_url(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        settings = Settings()
        assert settings.effective_broker_url == "redis://localhost:6379/0"

    def test_effective_broker_url_uses_celery_url(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        monkeypatch.setenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
        settings = Settings()
        assert settings.effective_broker_url == "redis://localhost:6379/1"

    def test_effective_broker_url_none_without_redis(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.delenv("REDIS_URL", raising=False)
        monkeypatch.delenv("CELERY_BROKER_URL", raising=False)
        settings = Settings()
        assert settings.effective_broker_url is None

    def test_effective_result_backend_same_as_broker(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
        monkeypatch.setenv("APP_ENV", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        settings = Settings()
        assert settings.effective_result_backend == "redis://localhost:6379/0"
