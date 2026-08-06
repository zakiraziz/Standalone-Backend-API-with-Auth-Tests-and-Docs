class TestSecurityHeaders:
    def test_security_headers_present(self, client):
        response = client.get("/health")
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert response.headers.get("X-XSS-Protection") == "1; mode=block"
        assert "max-age" in response.headers.get("Strict-Transport-Security", "")
        assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert response.headers.get("Cache-Control") == "no-store"
        assert "Permissions-Policy" in response.headers
        assert "Content-Security-Policy" in response.headers
        assert "frame-ancestors 'none'" in response.headers.get("Content-Security-Policy", "")

    def test_security_headers_on_all_responses(self, client):
        response = client.get("/")
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert response.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"

    def test_rate_limit_headers_present(self, client):
        response = client.get("/")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers


class TestHealthEndpoints:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data

    def test_readiness_check(self, client):
        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["database"] == "connected"


class TestUnauthorizedAccess:
    def test_notes_require_auth(self, client):
        response = client.get("/notes/")
        assert response.status_code == 401

    def test_create_note_requires_auth(self, client):
        response = client.post("/notes/", json={"title": "Test", "content": "Test"})
        assert response.status_code == 401

    def test_update_note_requires_auth(self, client):
        response = client.put("/notes/some-id", json={"title": "Test"})
        assert response.status_code == 401

    def test_delete_note_requires_auth(self, client):
        response = client.delete("/notes/some-id")
        assert response.status_code == 401

    def test_invalid_token_rejected(self, client):
        response = client.get("/notes/", headers={"Authorization": "Bearer invalid.token.here"})
        assert response.status_code == 401

    def test_expired_token_rejected(self, client, expired_token):
        response = client.get("/notes/", headers={"Authorization": f"Bearer {expired_token}"})
        assert response.status_code == 401

    def test_malformed_token_rejected(self, client):
        response = client.get("/notes/", headers={"Authorization": "Bearer not-a-valid-jwt"})
        assert response.status_code == 401

    def test_no_auth_header_rejected(self, client):
        response = client.get("/notes/")
        assert response.status_code == 401

    def test_token_with_wrong_audience_rejected(self, client, registered_user):
        import jwt

        from z2.config import settings

        token = jwt.encode(
            {
                "sub": str(registered_user.id),
                "username": registered_user.username,
                "exp": 9999999999,
                "aud": "wrong-audience",
                "iss": settings.token_issuer,
            },
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get("/notes/", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401

    def test_token_with_wrong_issuer_rejected(self, client, registered_user):
        import jwt

        from z2.config import settings

        token = jwt.encode(
            {
                "sub": str(registered_user.id),
                "username": registered_user.username,
                "exp": 9999999999,
                "aud": "z2-api-client",
                "iss": "evil-issuer",
            },
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get("/notes/", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


class TestAuthorizationBoundaries:
    def test_user_cannot_access_other_users_note(self, client, auth_headers, other_user_headers, registered_user, db_session):
        from z2.models.note import Note

        # Create a note owned by the main user
        note = Note(title="Private Note", content="Secret content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)

        # The other user should NOT be able to read this note
        response = client.get(f"/notes/{note.id}", headers=other_user_headers)
        assert response.status_code == 404

        # The other user should NOT be able to update this note
        response = client.put(
            f"/notes/{note.id}",
            json={"title": "Hacked"},
            headers=other_user_headers,
        )
        assert response.status_code == 404

        # The other user should NOT be able to delete this note
        response = client.delete(f"/notes/{note.id}", headers=other_user_headers)
        assert response.status_code == 404

    def test_user_cannot_list_other_users_notes(self, client, auth_headers, other_user_headers, registered_user, db_session):
        from z2.models.note import Note

        note = Note(title="Private Note", content="Secret content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()

        response = client.get("/notes/", headers=other_user_headers)
        assert response.status_code == 200
        assert response.json() == []


class TestInputValidation:
    def test_register_weak_password_short(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "user1", "email": "user1@example.com", "password": "Short1"},
        )
        assert response.status_code == 422

    def test_register_weak_password_no_uppercase(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "user1", "email": "user1@example.com", "password": "alllowercase1"},
        )
        assert response.status_code == 422

    def test_register_weak_password_no_digit(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "user1", "email": "user1@example.com", "password": "NoDigitsHere"},
        )
        assert response.status_code == 422

    def test_register_password_with_whitespace(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "user1", "email": "user1@example.com", "password": " Validpass1 "},
        )
        assert response.status_code == 422

    def test_create_note_invalid_uuid(self, client, auth_headers):
        response = client.get("/notes/not-a-valid-uuid", headers=auth_headers)
        assert response.status_code == 400

    def test_update_note_invalid_uuid(self, client, auth_headers):
        response = client.put("/notes/not-a-valid-uuid", json={"title": "Test"}, headers=auth_headers)
        assert response.status_code == 400

    def test_delete_note_invalid_uuid(self, client, auth_headers):
        response = client.delete("/notes/not-a-valid-uuid", headers=auth_headers)
        assert response.status_code == 400

    def test_list_notes_negative_skip(self, client, auth_headers):
        response = client.get("/notes/?skip=-1", headers=auth_headers)
        assert response.status_code == 422

    def test_list_notes_limit_too_large(self, client, auth_headers):
        response = client.get("/notes/?limit=1000", headers=auth_headers)
        assert response.status_code == 422

    def test_update_note_empty_body(self, client, auth_headers, registered_user, db_session):
        from z2.models.note import Note

        note = Note(title="Original", content="Original content", owner_id=registered_user.id)
        db_session.add(note)
        db_session.commit()
        db_session.refresh(note)

        response = client.put(
            f"/notes/{note.id}",
            json={},
            headers=auth_headers,
        )
        assert response.status_code == 422