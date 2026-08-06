class TestAuthEndpoints:
    def test_register_success(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "newuser", "email": "new@example.com", "password": "Validpass1"},
        )
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["expires_in"] > 0

    def test_register_duplicate_username(self, client, registered_user):
        response = client.post(
            "/auth/register",
            json={"username": "testuser", "email": "other@example.com", "password": "Validpass1"},
        )
        assert response.status_code == 409

    def test_register_duplicate_email(self, client, registered_user):
        response = client.post(
            "/auth/register",
            json={"username": "otheruser", "email": "test@example.com", "password": "Validpass1"},
        )
        assert response.status_code == 409

    def test_register_invalid_password(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "newuser", "email": "new@example.com", "password": "short"},
        )
        assert response.status_code == 422

    def test_register_missing_fields(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "newuser", "email": "new@example.com"},
        )
        assert response.status_code == 422

    def test_login_success(self, client, registered_user):
        response = client.post(
            "/auth/login",
            data={"username": "testuser", "password": "Testpass1"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "expires_in" in data
        assert data["expires_in"] > 0

    def test_login_wrong_password(self, client, registered_user):
        response = client.post(
            "/auth/login",
            data={"username": "testuser", "password": "Wrongpass1"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self, client):
        response = client.post(
            "/auth/login",
            data={"username": "nobody", "password": "Validpass1"},
        )
        assert response.status_code == 401

    def test_login_missing_fields(self, client):
        response = client.post(
            "/auth/login",
            data={"username": "testuser"},
        )
        assert response.status_code == 422

    def test_notes_endpoint_requires_auth(self, client):
        response = client.get("/notes/")
        assert response.status_code == 401

    def test_notes_endpoint_rejects_invalid_token(self, client):
        response = client.get("/notes/", headers={"Authorization": "Bearer invalid.token.here"})
        assert response.status_code == 401