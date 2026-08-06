"""Celery background task system for asynchronous jobs.

Provides email sending, note indexing, and other background jobs.
Uses Redis as the broker/result backend. Gracefully no-ops when
Celery/Redis are not configured (e.g., development without Redis).
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Lazily initialized Celery app; None when Celery/Redis unavailable
_celery_app = None


def get_celery_app():
    """Return the Celery app or None if not configured."""
    global _celery_app
    if _celery_app is not None:
        return _celery_app

    try:
        from z2.config import settings

        broker_url = settings.effective_broker_url
        result_backend = settings.effective_result_backend

        if not broker_url:
            logger.info("Celery disabled: no broker URL configured")
            return None

        from celery import Celery

        _celery_app = Celery(
            "z2",
            broker=broker_url,
            backend=result_backend,
            include=["z2.tasks.tasks"],
        )
        _celery_app.conf.update(
            task_serializer="json",
            accept_content=["json"],
            result_serializer="json",
            timezone="UTC",
            enable_utc=True,
            task_track_started=True,
            task_time_limit=300,  # 5 minutes max per task
            task_soft_time_limit=240,
            worker_max_tasks_per_child=200,  # Prevent memory leaks
            broker_connection_retry_on_startup=True,
        )
        logger.info("Celery configured with broker=%s", broker_url)
        return _celery_app
    except ImportError:
        logger.warning("celery package not installed. Background tasks disabled.")
        return None
    except Exception as exc:
        logger.warning("Failed to initialize Celery: %s. Background tasks disabled.", exc)
        return None


# Module-level app for `celery -A z2.tasks worker` CLI compatibility
app = get_celery_app()


# Public API: enqueue an asynchronous email task (never blocks)
def send_welcome_email(username: str, email: str) -> bool:
    """Send a welcome email asynchronously via Celery.

    Returns True if the task was enqueued, False if Celery is unavailable
    (in which case the caller can decide to inline-process or ignore).
    """
    celery_app = get_celery_app()
    if celery_app is None:
        logger.info("Celery unavailable; skipping welcome email to %s", email)
        return False

    from z2.tasks.tasks import send_welcome_email_task

    send_welcome_email_task.delay(username=username, email=email)
    logger.info("Enqueued welcome email task for %s", email)
    return True


__all__ = ["app", "get_celery_app", "send_welcome_email"]
