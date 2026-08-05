import importlib
import sys
from pathlib import Path


def test_alembic_uses_database_url_environment(monkeypatch):
    project_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(project_root / "src"))

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/db")

    if "migrations.env" in sys.modules:
        del sys.modules["migrations.env"]

    env_module = importlib.import_module("migrations.env")
    env_module = importlib.reload(env_module)

    assert env_module.config.get_main_option("sqlalchemy.url") == "postgresql://user:pass@host/db"
