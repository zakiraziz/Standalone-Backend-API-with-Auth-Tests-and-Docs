# =============================================================================
# Z2 API + Frontend Production Dockerfile
# Multi-stage build for minimal production image
# Stage 1: Build frontend
# Stage 2: Build Python backend
# Stage 3: Combine both for serving
# =============================================================================

# --- Stage 1: Build frontend ---
FROM node:20-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install
COPY frontend/ .
RUN npm run build

# --- Stage 2: Python dependencies ---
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

# --- Stage 3: Runtime ---
FROM base AS runtime
COPY --from=dependencies /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=dependencies /usr/local/bin /usr/local/bin
COPY pyproject.toml alembic.ini ./
COPY migrations/ migrations/
COPY src/ src/

# Copy built frontend
COPY --from=frontend-build /frontend/dist/ frontend/dist/

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

EXPOSE 8000

USER appuser

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run API server (which also serves frontend static files)
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn z2.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]

# Celery worker entrypoint (override CMD to run: docker run z2-api celery -A z2.tasks worker --loglevel=info)
ENTRYPOINT ["sh", "-c"]
