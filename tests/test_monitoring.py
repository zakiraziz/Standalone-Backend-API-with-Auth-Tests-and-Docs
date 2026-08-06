"""Tests for monitoring, metrics, and request tracing features."""

import uuid

from z2.metrics import metrics_available


class TestRequestID:
    def test_request_id_in_response(self, client):
        response = client.get("/health")
        assert "X-Request-ID" in response.headers
        request_id = response.headers["X-Request-ID"]
        uuid.UUID(request_id)

    def test_request_id_preserved_from_client(self, client):
        custom_id = str(uuid.uuid4())
        response = client.get("/health", headers={"X-Request-ID": custom_id})
        assert response.headers["X-Request-ID"] == custom_id

    def test_request_id_unique_per_request(self, client):
        r1 = client.get("/health")
        r2 = client.get("/health")
        assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]


class TestMetrics:
    def test_metrics_endpoint_exists(self, client):
        response = client.get("/metrics")
        assert response.status_code == 200

    def test_metrics_content_type(self, client):
        response = client.get("/metrics")
        assert "text/plain" in response.headers["content-type"]

    def test_metrics_contains_request_count(self, client):
        client.get("/health")
        response = client.get("/metrics")
        if metrics_available():
            assert b"z2_http_requests_total" in response.content or b"z2_http" in response.content


class TestCeleryTasks:
    def test_send_welcome_email_without_redis(self):
        from z2.tasks import send_welcome_email
        result = send_welcome_email("testuser", "test@example.com")
        assert result is False

    def test_celery_app_is_none_without_redis(self):
        from z2.tasks import app
        assert app is None