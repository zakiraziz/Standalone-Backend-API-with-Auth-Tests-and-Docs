# =============================================================================
# Z2 API Production Dockerfile
# Multi-stage build for minimal production image
# Supports both API server and Celery worker via CMD override
# =============================================================================

FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Install system dependencies for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

FROM base AS dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM base AS runtime
COPY --from=dependencies /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=dependencies /usr/local/bin /usr/local/bin
COPY pyproject.toml alembic.ini ./
COPY migrations/ migrations/
COPY src/ src/

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

EXPOSE 8000

USER appuser

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Default: run API server
# Override CMD for Celery worker:
#   docker run ... z2-api celery -A z2.tasks worker --loglevel=info
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn z2.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]