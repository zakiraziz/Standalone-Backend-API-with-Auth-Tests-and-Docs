"""Tests for tasks module covering task functions and registration."""

from z2.tasks import app, get_celery_app, send_welcome_email
from z2.tasks.tasks import (
    cleanup_expired_tokens_task,
    send_password_reset_email_task,
    send_welcome_email_task,
)


class TestTaskRegistration:
    def test_celery_app_none_without_redis(self):
        assert app is None

    def test_get_celery_app_none_without_redis(self):
        assert get_celery_app() is None

    def test_send_welcome_email_returns_false_without_celery(self):
        result = send_welcome_email("testuser", "test@example.com")
        assert result is False


class TestTaskFunctions:
    def test_send_welcome_email_task(self):
        result = send_welcome_email_task("testuser", "test@example.com")
        assert result["status"] == "sent"
        assert result["username"] == "testuser"
        assert result["email"] == "test@example.com"

    def test_send_password_reset_email_task(self):
        result = send_password_reset_email_task("test@example.com", "reset-token-123")
        assert result["status"] == "sent"
        assert result["email"] == "test@example.com"

    def test_cleanup_expired_tokens_task(self):
        result = cleanup_expired_tokens_task()
        assert result["status"] == "completed"
        assert "message" in result
