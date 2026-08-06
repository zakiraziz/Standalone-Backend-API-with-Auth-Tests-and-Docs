"""Tests for security middleware and middleware components."""


from z2.middleware import (
    RateLimitMiddleware,
)


class TestSecurityHeadersMiddleware:
    def test_content_security_policy_header(self, client):
        response = client.get("/health")
        assert response.headers.get("Content-Security-Policy") is not None

    def test_permissions_policy_header(self, client):
        response = client.get("/health")
        assert response.headers.get("Permissions-Policy") is not None

    def test_xss_protection_header(self, client):
        response = client.get("/health")
        assert response.headers.get("X-XSS-Protection") == "1; mode=block"

    def test_hsts_header(self, client):
        response = client.get("/health")
        assert "max-age" in response.headers.get("Strict-Transport-Security", "")

    def test_cache_control_no_store(self, client):
        response = client.get("/health")
        assert response.headers.get("Cache-Control") == "no-store"

    def test_referrer_policy_header(self, client):
        response = client.get("/health")
        assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


class TestRequestIDMiddleware:
    def test_request_id_generated(self, client):
        response = client.get("/health")
        assert "X-Request-ID" in response.headers

    def test_request_id_preserved_from_client(self, client):
        custom_id = "test-request-id-12345"
        response = client.get("/health", headers={"X-Request-ID": custom_id})
        assert response.headers["X-Request-ID"] == custom_id

    def test_request_id_unique_per_request(self, client):
        r1 = client.get("/health")
        r2 = client.get("/health")
        assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]


class TestRequestSizeLimitMiddleware:
    def test_request_within_limit(self, client, auth_headers):
        response = client.post(
            "/notes/",
            json={"title": "Test", "content": "Test"},
            headers=auth_headers,
        )
        assert response.status_code == 201

    def test_request_too_large(self, client, auth_headers):
        large_content = "A" * (11 * 1024 * 1024)
        response = client.post(
            "/notes/",
            json={"title": "Test", "content": large_content},
            headers=auth_headers,
        )
        assert response.status_code == 413


class TestRateLimitMiddleware:
    def test_rate_limit_exceeded(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from z2.database import create_all_tables, dispose_database, init_database

        test_app = FastAPI()
        test_app.add_middleware(RateLimitMiddleware, calls=5, period=60)

        @test_app.get("/test")
        def test_endpoint():
            return {"ok": True}

        init_database("sqlite:///./test_rate_limit.db")
        create_all_tables()

        try:
            with TestClient(test_app) as c:
                for _ in range(5):
                    response = c.get("/test")
                    assert response.status_code == 200

                response = c.get("/test")
                assert response.status_code == 429
                assert "Retry-After" in response.headers
        finally:
            dispose_database()
            import os

            if os.path.exists("test_rate_limit.db"):
                os.remove("test_rate_limit.db")


class TestCSRFProtectionMiddleware:
    def test_csrf_skipped_for_safe_methods(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_csrf_skipped_for_auth_endpoints(self, client):
        response = client.post(
            "/auth/register",
            json={"username": "csrfuser", "email": "csrf@example.com", "password": "Validpass1"},
        )
        assert response.status_code == 201

    def test_csrf_blocks_mismatched_tokens(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from z2.middleware import CSRFProtectionMiddleware

        test_app = FastAPI()
        test_app.add_middleware(CSRFProtectionMiddleware)

        @test_app.post("/protected")
        def protected():
            return {"ok": True}

        with TestClient(test_app) as c:
            response = c.post(
                "/protected",
                headers={"X-CSRF-Token": "wrong-token"},
                cookies={"csrf_token": "different-cookie-token"},
            )
            assert response.status_code == 403

    def test_csrf_sets_cookie_on_first_request(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from z2.middleware import CSRFProtectionMiddleware

        test_app = FastAPI()
        test_app.add_middleware(CSRFProtectionMiddleware)

        @test_app.post("/protected")
        def protected():
            return {"ok": True}

        with TestClient(test_app) as c:
            response = c.post("/protected")
            assert "csrf_token" in response.cookies

    def test_csrf_allows_matching_tokens(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from z2.middleware import CSRFProtectionMiddleware

        test_app = FastAPI()
        test_app.add_middleware(CSRFProtectionMiddleware)

        @test_app.post("/protected")
        def protected():
            return {"ok": True}

        with TestClient(test_app) as c:
            import secrets

            token = secrets.token_urlsafe(32)
            response = c.post(
                "/protected",
                headers={"X-CSRF-Token": token},
                cookies={"csrf_token": token},
            )
            assert response.status_code == 200


class TestRequestLoggingMiddleware:
    def test_request_logging_no_errors(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_request_logging_error_path(self, client):
        response = client.get("/notes/nonexistent-id")
        assert response.status_code in (400, 401, 404)

