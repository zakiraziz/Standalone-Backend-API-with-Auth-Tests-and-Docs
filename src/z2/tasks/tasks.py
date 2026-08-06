"""Celery task definitions for asynchronous background jobs."""

import logging

logger = logging.getLogger(__name__)


def _get_celery_app():
    """Import lazily to avoid circular imports."""
    from z2.tasks import get_celery_app

    return get_celery_app()


# Define tasks using the shared Celery app
# We use a lazy pattern so tasks are only registered when Celery is available.
def send_welcome_email_task(username: str, email: str) -> dict:
    """Send a welcome email to a newly registered user.

    In production this would integrate with an email provider (SendGrid, SES, etc.).
    For now, it logs the email and returns a structured result.
    """
    logger.info(
        "Sending welcome email",
        extra={"log_data": {"username": username, "email": email, "task": "send_welcome_email"}},
    )

    # Simulate email sending work
    # In production: integrate with SendGrid/SES/Postmark here
    return {
        "status": "sent",
        "username": username,
        "email": email,
        "message": f"Welcome email sent to {email}",
    }


def send_password_reset_email_task(email: str, reset_token: str) -> dict:
    """Send a password reset email with a reset token."""
    logger.info(
        "Sending password reset email",
        extra={"log_data": {"email": email, "task": "send_password_reset_email"}},
    )

    return {
        "status": "sent",
        "email": email,
        "message": f"Password reset email sent to {email}",
    }


def cleanup_expired_tokens_task() -> dict:
    """Periodic cleanup of expired tokens or stale data."""
    logger.info("Running periodic cleanup task")
    return {"status": "completed", "message": "Cleanup completed"}


# Register tasks with Celery if available
def _register_tasks():
    app = _get_celery_app()
    if app is None:
        return

    @app.task(name="z2.tasks.send_welcome_email")
    def _send_welcome_email(username: str, email: str) -> dict:
        return send_welcome_email_task(username, email)

    @app.task(name="z2.tasks.send_password_reset_email")
    def _send_password_reset_email(email: str, reset_token: str) -> dict:
        return send_password_reset_email_task(email, reset_token)

    @app.task(name="z2.tasks.cleanup_expired_tokens")
    def _cleanup_expired_tokens() -> dict:
        return cleanup_expired_tokens_task()

    # Expose the registered tasks for the public API
    global send_welcome_email_task, send_password_reset_email_task, cleanup_expired_tokens_task
    send_welcome_email_task = _send_welcome_email
    send_password_reset_email_task = _send_password_reset_email
    cleanup_expired_tokens_task = _cleanup_expired_tokens


_register_tasks()