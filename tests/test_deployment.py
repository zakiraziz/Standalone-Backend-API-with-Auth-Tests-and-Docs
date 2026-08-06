import importlib
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError


def test_alembic_uses_database_url_environment(monkeypatch):
    project_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(project_root / "src"))

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/db")

    if "migrations.env" in sys.modules:
        del sys.modules["migrations.env"]

    env_module = importlib.import_module("migrations.env")
    env_module = importlib.reload(env_module)

    assert env_module.config.get_main_option("sqlalchemy.url") == "postgresql://user:pass@host/db"


class TestProductionConfig:
    def test_insecure_default_jwt_secret_rejected(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "change-me-in-production")
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")

        with pytest.raises(ValidationError):
            Settings()

    def test_missing_jwt_secret_in_production_rejected(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")

        with pytest.raises(ValidationError):
            Settings()

    def test_missing_cors_origins_in_production_rejected(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
        monkeypatch.delenv("CORS_ORIGINS", raising=False)

        with pytest.raises(ValidationError):
            Settings()

    def test_debug_true_in_production_rejected(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
        monkeypatch.setenv("DEBUG", "true")

        with pytest.raises(ValidationError):
            Settings()

    def test_valid_production_config(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
        monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com,https://admin.example.com")
        monkeypatch.setenv("DEBUG", "false")

        settings = Settings()
        assert settings.is_production
        assert not settings.debug
        assert settings.cors_origins == ["https://app.example.com", "https://admin.example.com"]

    def test_cors_origins_parsing_from_comma_separated(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("CORS_ORIGINS", "https://one.com, https://two.com")
        settings = Settings()
        assert settings.cors_origins == ["https://one.com", "https://two.com"]

    def test_strong_secret_allowed(self, monkeypatch):
        from z2.config import Settings

        monkeypatch.setenv("JWT_SECRET_KEY", "x" * 100)
        settings = Settings()
        assert settings.jwt_secret_key == "x" * 100