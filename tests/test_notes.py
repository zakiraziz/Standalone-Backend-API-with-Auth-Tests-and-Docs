from uuid import uuid4

import pytest

from z2.auth import create_access_token
from z2.models.note import Note


@pytest.fixture
def auth_headers(client, registered_user):
    token = create_access_token(data={"sub": str(registered_user.id), "username": registered_user.username})
    return {"Authorization": f"Bearer {token}"}


class TestNotesCRUD:
    def test_create_note_success(self, client, auth_headers):
        response = client.post(
            "/notes/",
            json={"title": "Test Note", "content": "Test content"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Note"
        assert data["content"] == "Test content"
        assert "id" in data
        assert "owner_id" in data

    def test_create_note_unauthorized(self, client):
        response = client.post(
            "/notes/",
            json={"title": "Test Note", "content": "Test content"},
        )
        assert response.status_code == 401

    def test_create_note_invalid_data(self, client, auth_headers):
        response = client.post(
            "/notes/",
            json={"title": "", "content": "Test content"},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_list_notes_empty(self, client, auth_headers):
        response = client.get("/notes/", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == []

    def test_list_notes_with_notes(self, client, auth_headers, registered_user, db_session):
        note = Note(title="Existing Note", content="Existing content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)
        response = client.get("/notes/", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "Existing Note"

    def test_get_note_success(self, client, auth_headers, registered_user, db_session):
        note = Note(title="Fetch Note", content="Fetch content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)
        note_id = str(note.id)
        response = client.get(f"/notes/{note_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["title"] == "Fetch Note"

    def test_get_note_not_found(self, client, auth_headers):
        fake_id = str(uuid4())
        response = client.get(f"/notes/{fake_id}", headers=auth_headers)
        assert response.status_code == 404

    def test_get_note_unauthorized(self, client):
        response = client.get("/notes/some-id")
        assert response.status_code == 401

    def test_update_note_success(self, client, auth_headers, registered_user, db_session):
        note = Note(title="Original", content="Original content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)
        note_id = str(note.id)
        response = client.put(
            f"/notes/{note_id}",
            json={"title": "Updated"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["title"] == "Updated"

    def test_update_note_not_found(self, client, auth_headers):
        fake_id = str(uuid4())
        response = client.put(
            f"/notes/{fake_id}",
            json={"title": "Updated"},
            headers=auth_headers,
        )
        assert response.status_code == 404

    def test_delete_note_success(self, client, auth_headers, registered_user, db_session):
        note = Note(title="Delete Me", content="Delete content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)
        note_id = str(note.id)
        response = client.delete(f"/notes/{note_id}", headers=auth_headers)
        assert response.status_code == 204

    def test_delete_note_not_found(self, client, auth_headers):
        fake_id = str(uuid4())
        response = client.delete(f"/notes/{fake_id}", headers=auth_headers)
        assert response.status_code == 404

    def test_delete_note_unauthorized(self, client):
        response = client.delete("/notes/some-id")
        assert response.status_code == 401

    def test_create_note_content_near_limit(self, client, auth_headers):
        response = client.post(
            "/notes/",
            json={"title": "Test Note", "content": "A" * 100000},
            headers=auth_headers,
        )
        assert response.status_code == 201

    def test_create_note_content_too_long(self, client, auth_headers):
        response = client.post(
            "/notes/",
            json={"title": "Test Note", "content": "A" * 100001},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_list_notes_pagination(self, client, auth_headers, registered_user, db_session):
        from z2.models.note import Note

        for i in range(105):
            note = Note(title=f"Note {i}", content=f"Content {i}", owner_id=registered_user.id)
            db_session.add(note)
        db_session.commit()

        # Test default limit of 100
        response = client.get("/notes/", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()) == 100

        # Test skip pagination
        response = client.get("/notes/?skip=100&limit=10", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()) == 5
