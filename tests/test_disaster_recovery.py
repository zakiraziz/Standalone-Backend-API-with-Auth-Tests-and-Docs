"""Disaster recovery tests: backup → restore → verify data intact."""
import shutil
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from z2.database import init_database, create_all_tables, dispose_database
from z2.main import app
from z2.config import settings


def unique(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


@pytest.fixture(scope="module")
def setup():
    db_dir = tempfile.mkdtemp(prefix="z2_dr_")
    db_path = Path(db_dir) / "test_db.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    old_url = settings.database_url
    settings.database_url = db_url
    init_database(db_url)
    create_all_tables()
    client = TestClient(app)
    yield {"client": client, "db_path": db_path, "db_dir": Path(db_dir)}
    dispose_database()
    settings.database_url = old_url
    shutil.rmtree(db_dir, ignore_errors=True)


def _register(client):
    username = unique("dr_user")
    r = client.post("/auth/register", json={
        "username": username, "email": f"{username}@test.com", "password": "SecurePass123"})
    assert r.status_code == 201, f"Register failed: {r.text}"
    return username, r.json()["access_token"]


def _create_note(client, token, title, content):
    r = client.post("/notes/", json={"title": title, "content": content},
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, f"Create note failed: {r.text}"
    return r.json()


class TestDisasterRecovery:
    def test_backup_restore_preserves_data(self, setup):
        client = setup["client"]
        db_path = setup["db_path"]
        backup_path = setup["db_dir"] / "backup.db"

        # Create data
        u1, t1 = _register(client)
        u2, t2 = _register(client)
        _create_note(client, t1, "Backup test note", "This should survive a restore")
        _create_note(client, t2, "Second user note", "This should also survive")

        # Verify data exists
        notes1 = client.get("/notes/", headers={"Authorization": f"Bearer {t1}"}).json()
        assert len(notes1) == 1 and notes1[0]["title"] == "Backup test note"

        # Backup
        shutil.copy2(db_path, backup_path)
        assert backup_path.exists() and backup_path.stat().st_size > 0

        # Dispose DB connection so file can be deleted on Windows
        dispose_database()

        # Simulate DB loss
        db_path.unlink()
        assert not db_path.exists()

        # Restore
        shutil.copy2(backup_path, db_path)

        # Reinit and verify
        init_database(settings.database_url)
        vc = TestClient(app)

        # Login proves users survived
        lr = vc.post("/auth/login", data={"username": u1, "password": "SecurePass123"})
        assert lr.status_code == 200, f"Login after restore failed: {lr.text}"
        t1r = lr.json()["access_token"]

        # Notes survived
        nr = vc.get("/notes/", headers={"Authorization": f"Bearer {t1r}"}).json()
        assert len(nr) == 1 and nr[0]["title"] == "Backup test note"
        assert nr[0]["content"] == "This should survive a restore"

        # Second user also survived
        lr2 = vc.post("/auth/login", data={"username": u2, "password": "SecurePass123"})
        assert lr2.status_code == 200
        t2r = lr2.json()["access_token"]
        nr2 = vc.get("/notes/", headers={"Authorization": f"Bearer {t2r}"}).json()
        assert len(nr2) == 1 and nr2[0]["title"] == "Second user note"

    def test_backup_file_not_empty(self, setup):
        db_path = setup["db_path"]
        backup_path = setup["db_dir"] / "backup2.db"
        _, token = _register(setup["client"])
        _create_note(setup["client"], token, "Another note", "content for backup test")
        shutil.copy2(db_path, backup_path)
        assert backup_path.stat().st_size > 1024

    def test_restore_creates_usable_db(self, setup):
        db_path = setup["db_path"]
        backup_path = setup["db_dir"] / "backup3.db"
        _, token = _register(setup["client"])
        _create_note(setup["client"], token, "Restore me", "content here")
        shutil.copy2(db_path, backup_path)

        dispose_database()
        db_path.unlink()
        shutil.copy2(backup_path, db_path)

        import sqlite3
        conn = sqlite3.connect(db_path)
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        notes = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        conn.close()
        assert users >= 1, "Restored DB should have users"
        assert notes >= 1, "Restored DB should have notes"