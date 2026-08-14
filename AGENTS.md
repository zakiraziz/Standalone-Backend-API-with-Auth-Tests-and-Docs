# AGENTS.md

## Commands

### Run tests
```bash
pytest
```

### Run linter
```bash
ruff check src/ tests/
```

### Run linter with auto-fix
```bash
ruff check --fix src/ tests/
```

### Run the development server
```bash
python -m uvicorn z2.main:app --reload
```

### Apply database migrations
```bash
alembic upgrade head
```

### Create a new migration
```bash
alembic revision --autogenerate -m "description"
```

### Generate a strong JWT secret
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Run security scans
```bash
# Bandit security scanner
bandit -r src/ -ll -q

# Gitleaks secret scanner
gitleaks detect
```

### Run load tests
```bash
locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m
```

### Start monitoring stack
```bash
docker compose -f docker-compose.monitoring.yml up -d
```

### Run Celery worker (requires Redis)
```bash
celery -A z2.tasks worker --loglevel=info
```

### Run frontend dev server
```bash
cd frontend
npm install
npm run dev
```

### Build frontend for production
```bash
cd frontend
npm run build
```

### Run frontend lint
```bash
cd frontend
npm run lint
```

## Environment

- Python 3.10+
- PostgreSQL for production, SQLite for testing
- Tests use SQLite file-based (`test_z2.db`) with StaticPool
- JWT secret key via `JWT_SECRET_KEY` env var (REQUIRED in production, reject insecure placeholders)
- Database URL via `DATABASE_URL` env var
- CORS origins via comma-separated `CORS_ORIGINS` env var (REQUIRED in production)
- `APP_ENV` must be `production` in production; `DEBUG` must be `false`
- Redis via `REDIS_URL` for distributed caching and Celery (optional)
- Prometheus metrics via `ENABLE_METRICS` (default: true)
- Request tracing via `ENABLE_REQUEST_TRACING` (default: true)

## Architecture

- `src/z2/main.py` - FastAPI app, middleware registration, error handlers, health endpoints
- `src/z2/config/` - Pydantic settings with production security validation
- `src/z2/auth/` - JWT token creation/decoding with `iss`/`aud` validation
- `src/z2/routes/` - Auth and notes route handlers
- `src/z2/middleware/` - Security headers, rate limiting, request size limits, request logging, request ID tracing
- `src/z2/cache/` - TTL-based in-process caching with Redis distributed cache support
- `src/z2/metrics/` - Prometheus metrics instrumentation
- `src/z2/tasks/` - Celery background task system
- `src/z2/database/` - SQLAlchemy engine setup with connection pooling
- `src/z2/models/` - SQLAlchemy ORM models
- `src/z2/validation/` - Pydantic request/response schemas

## Testing Conventions

- Tests use `conftest.py` with SQLite StaticPool for isolation
- Rate limits are set high in tests (10000 calls/3600s) to avoid flakiness
- `JWT_SECRET_KEY` must be at least 42 chars in test env
- Test coverage threshold: 80% minimum (enforced via pyproject.toml)
- New tests required for: validation edge cases, auth boundaries, security scenarios, monitoring, caching, background tasks

## Production Rules

1. Never commit `.env` files
2. `JWT_SECRET_KEY` must be a strong random value, never a placeholder
3. `CORS_ORIGINS` must contain only trusted frontend domains
4. `DEBUG` must always be `false` in production
5. All secrets come from environment variables only
6. Run `gitleaks detect` and `bandit -r src/ -ll` before deployment
7. Use semantic versioning for releases (v1.0.0 format)
8. Update CHANGELOG.md before each release
9. Run load tests before major releases
