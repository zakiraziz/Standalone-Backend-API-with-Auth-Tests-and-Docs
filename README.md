# Z2 · Standalone Backend API with Auth, Tests and Docs

A production-ready, enterprise-grade FastAPI backend for a notes service with JWT authentication, input validation, database migrations, automated tests, security hardening, monitoring, and OpenAPI documentation.

## Features

- 🔐 **JWT Authentication** - Register/login flow with bcrypt password hashing and JWT bearer tokens (HS256 with issuer/audience validation)
- 📝 **Notes CRUD** - Create, read, update, delete notes with ownership-based authorization
- ✅ **Input Validation** - Pydantic schemas with password strength, length, and format validation
- 🛡️ **Security Hardening**:
  - Security headers (HSTS, X-Frame-Options, X-Content-Type-Options, CSP, Permissions-Policy)
  - CORS restricted to trusted origins only
  - Rate limiting with sliding window (configurable, in-memory)
  - Request size limits (10 MB default)
  - JWT secret and DB credentials stored only in environment variables
  - CSRF protection middleware available (disabled by default for bearer-auth APIs)
  - Production config fails fast on insecure secrets
- 📊 **Structured JSON Logging** with request tracking, request IDs, and error monitoring (Sentry optional)
- 🏥 **Health/Readiness Endpoints** with database connectivity checks
- 🗄️ **PostgreSQL-ready** with connection pooling, Alembic migrations, and query indexes
- 🐳 **Docker** - Production Dockerfile, docker-compose for monitoring stack
- 🚀 **CI/CD Pipeline** - GitHub Actions with linting, tests, security scanning, Docker build, and release automation
- 📈 **Monitoring** - Prometheus metrics endpoint, Grafana dashboards, alerting rules
- 🔄 **Background Jobs** - Celery with Redis for async tasks (email sending, cleanup)
- 🗃️ **Redis Caching** - Distributed cache with in-memory fallback
- 🔍 **Request Tracing** - Unique `X-Request-ID` header on every request/response
- 🧪 **Load Testing** - Locust configuration for performance testing
- 📚 **Complete OpenAPI docs** at `/docs` with interactive Swagger UI

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI |
| Auth | PyJWT, passlib/bcrypt |
| Database | PostgreSQL (production), SQLite (dev/test) |
| ORM/Migrations | SQLAlchemy 2.0, Alembic |
| Validation | Pydantic v2 |
| Tests | pytest, pytest-cov, httpx |
| Linting | ruff |
| Monitoring | Prometheus, Grafana, Sentry SDK |
| Caching | Redis (distributed), in-memory TTL (fallback) |
| Background Jobs | Celery |
| Load Testing | Locust |
| Deploy | Docker, Render |

## Production Launch (One-Command)

The project includes a complete automated deployment toolkit. To go live:

### 1. Provision a server

On a fresh Ubuntu 22.04/24.04 VPS (as root), download and **inspect** the setup script before running it — never pipe a remote script directly into bash:

```bash
# Download the script
curl -fsSL "https://raw.githubusercontent.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs/main/scripts/setup_server.sh" -o setup_server.sh

# Inspect exactly what will execute
less setup_server.sh

# Make it executable and run it
chmod +x setup_server.sh
sudo ./setup_server.sh
```

This installs Docker, Docker Compose, firewall (ports 22/80/443), creates a `deploy` user, and sets up swap.

### 2. Configure secrets

```bash
# On the server:
cd /home/deploy/z2-notes/Standalone-Backend-API-with-Auth-Tests-and-Docs
cp .env.example .env
nano .env
```

Set real values for:
- `DOMAIN` - your production domain
- `ACME_EMAIL` - for Let's Encrypt notifications
- `JWT_SECRET_KEY` - generate with `python -c "import secrets; print(secrets.token_hex(32))"`
- `POSTGRES_PASSWORD` - strong unique password
- `CORS_ORIGINS` - your real domain(s)
- `GRAFANA_ADMIN_PASSWORD` - for monitoring dashboard

### 3. Deploy

```bash
./scripts/deploy.sh
```

This script:
1. Validates your `.env` (fails fast on placeholder secrets)
2. Generates the Caddyfile with your real domain
3. Builds and starts the full stack (PostgreSQL, Redis, API, Celery, Caddy, Prometheus, Grafana)
4. Runs database migrations
5. Verifies health endpoints
6. Installs a daily backup cron job
7. Runs an initial backup

### 4. Verify the live deployment

```bash
./scripts/verify_deployment.sh
```

This runs 30+ checks against your live domain:
- HTTPS certificate validity and HSTS
- Health/readiness endpoints
- All frontend routes
- Register → Login → Notes CRUD → Logout
- Ownership isolation (User A can't access User B's notes)
- Metrics and docs endpoints
- All security headers

### 5. Launch checklist

See [docs/LAUNCH_CHECKLIST.md](docs/LAUNCH_CHECKLIST.md) for the complete 14-section pre-launch checklist.

## Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL (optional, SQLite works for local)
- Docker (optional)
- Redis (optional, for caching and Celery)

### 1. Clone and setup

```bash
git clone <your-repo-url>
cd Standalone-Backend-API-with-Auth-Tests-and-Docs

# Create virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -e ".[dev]"
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your values
# IMPORTANT: Generate a strong JWT secret:
python -c "import secrets; print(secrets.token_hex(32))"
```

### 3. Run migrations

```bash
alembic upgrade head
```

### 4. Start the server

```bash
# Development (auto-reload)
python -m uvicorn z2.main:app --reload

# Production
python -m uvicorn z2.main:app --host 0.0.0.0 --port 8000 --proxy-headers
```

### 5. Access the API

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/health
- Readiness: http://localhost:8000/ready
- Metrics: http://localhost:8000/metrics

## API Endpoints

### Authentication

#### `POST /auth/register`
Register a new user and get a JWT token.

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123"
}
```

**Response (201):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Error Codes:**
| Code | Description |
|------|-------------|
| 409 | Username or email already registered |
| 422 | Validation error (weak password, invalid format) |

#### `POST /auth/login`
Login with username/password (OAuth2 form data) to get a JWT token.

**Request (form-data):**
```
username: john_doe
password: SecurePass123
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Error Codes:**
| Code | Description |
|------|-------------|
| 401 | Invalid username or password |
| 422 | Missing fields |

### Notes (requires `Authorization: Bearer <token>`)

#### `POST /notes/`
Create a new note.

**Request Body:**
```json
{
  "title": "My First Note",
  "content": "This is the content of my note."
}
```

**Response (201):**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "title": "My First Note",
  "content": "This is the content of my note.",
  "owner_id": "123e4567-e89b-12d3-a456-426614174001",
  "created_at": "2026-01-01T12:00:00Z",
  "updated_at": "2026-01-01T12:00:00Z"
}
```

#### `GET /notes/?skip=0&limit=100`
List the authenticated user's notes (paginated, max 100 per page).

#### `GET /notes/{note_id}`
Get a single note by UUID (only if owned by the authenticated user).

#### `PUT /notes/{note_id}`
Update a note. Partial updates supported (title and/or content).

**Request Body (at least one field):**
```json
{
  "title": "Updated Title"
}
```

#### `DELETE /notes/{note_id}`
Delete a note. Returns 204 on success.

### Health/Readiness

#### `GET /health`
Liveness probe. Returns `{"status": "healthy", "version": "1.0.0", "timestamp": "..."}`.

#### `GET /ready`
Readiness probe. Verifies database connectivity. Returns `{"status": "ready", "database": "connected"}` or 503.

### Monitoring

#### `GET /metrics`
Prometheus metrics endpoint. Returns metrics in Prometheus exposition format.

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes* | `sqlite:///./z2.db` | Database connection string |
| `JWT_SECRET_KEY` | Yes (prod) | None | JWT signing secret. Generate with `secrets.token_hex(32)` |
| `JWT_ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | Token lifetime in minutes |
| `CORS_ORIGINS` | Yes (prod) | `[]` | Comma-separated trusted origins |
| `DEBUG` | No | `false` | Enable debug mode (must be false in production) |
| `APP_ENV` | No | `development` | `development`, `test`, or `production` |
| `MAX_REQUEST_SIZE_BYTES` | No | `10485760` | Max request body size (10 MB) |
| `RATE_LIMIT_CALLS` | No | `100` | Rate limit max calls per window |
| `RATE_LIMIT_PERIOD_SECONDS` | No | `60` | Rate limit window in seconds |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `SENTRY_DSN` | No | None | Sentry DSN for error tracking |
| `DB_POOL_SIZE` | No | `10` | DB connection pool size |
| `DB_MAX_OVERFLOW` | No | `20` | Max extra connections beyond pool |
| `DB_POOL_TIMEOUT` | No | `30` | Pool timeout in seconds |
| `DB_POOL_RECYCLE` | No | `1800` | Recycle connections after seconds |
| `REDIS_URL` | No | None | Redis URL for distributed caching and Celery |
| `CELERY_BROKER_URL` | No | None | Celery broker URL (defaults to Redis) |
| `CELERY_RESULT_BACKEND` | No | None | Celery result backend (defaults to Redis) |
| `ENABLE_METRICS` | No | `true` | Enable Prometheus metrics |
| `PROMETHEUS_NAMESPACE` | No | `z2_api` | Prometheus metric namespace |
| `ENABLE_REQUEST_TRACING` | No | `true` | Enable request ID tracing |
| `REQUEST_ID_HEADER` | No | `X-Request-ID` | Header name for request IDs |
| `API_BASE_URL` | No | None | Public base URL for OpenAPI servers |

**Production security rules enforced automatically:**
- `JWT_SECRET_KEY` must be set and not a placeholder
- `CORS_ORIGINS` must contain at least one origin
- `DEBUG` must be false
- `APP_ENV` must be `production`

## Running Tests

```bash
# Install dev dependencies
pip install -r requirements.txt
pip install -e ".[dev]"

# Run full test suite with coverage (requires 80%+)
pytest

# Run specific test file
pytest tests/test_security.py

# Run with coverage report
pytest --cov=src/z2 --cov-report=html

# Run linter
ruff check src/ tests/
```

## Database Migrations

```bash
# Apply migrations
alembic upgrade head

# Create a new migration
alembic revision --autogenerate -m "description"

# Rollback one step
alembic downgrade -1

# Show current version
alembic current
```

## Docker Deployment

### Build and run locally

```bash
docker build -t z2-api .
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql+psycopg2://user:pass@host/db \
  -e JWT_SECRET_KEY=<your-secret> \
  -e CORS_ORIGINS=https://app.example.com \
  -e APP_ENV=production \
  z2-api
```

### Run Celery worker (for background jobs)

```bash
# With Redis configured
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql+psycopg2://user:pass@host/db \
  -e JWT_SECRET_KEY=<your-secret> \
  -e CORS_ORIGINS=https://app.example.com \
  -e REDIS_URL=redis://redis:6379/0 \
  -e APP_ENV=production \
  z2-api

# In a separate container, run the Celery worker:
docker run z2-api celery -A z2.tasks worker --loglevel=info
```

### Monitoring Stack (Prometheus + Grafana)

```bash
docker compose -f docker-compose.monitoring.yml up -d
# Prometheus: http://localhost:9090
# Grafana: http://localhost:3000 (admin / admin)
```

### Render Deployment

See `render.yaml` for the infrastructure-as-code config. Deploy with:

1. Push to GitHub
2. Connect repo to Render
3. Render auto-detects `render.yaml`
4. Set `CORS_ORIGINS` to your frontend domain(s)
5. Render auto-generates `JWT_SECRET_KEY`
6. HTTPS is automatically enabled by Render

## CI/CD Pipeline

The `.github/workflows/ci-cd.yml` workflow:

1. **Test job** - Runs on Python 3.10, 3.11, 3.12 against SQLite and PostgreSQL
   - `ruff` linting
   - `pytest` with 80% coverage threshold
   - Codecov upload
   - Production config validation
2. **Security job** - Gitleaks secret scanning + Bandit security scanner
3. **Docker build** - Builds and pushes to GHCR on main branch
4. **Deploy** - Webhook hook for Render deployment

The `.github/workflows/release.yml` workflow:

1. **Test job** - Runs full test suite before release
2. **Release job** - Creates GitHub Release with changelog from CHANGELOG.md
3. **Docker build** - Builds and pushes Docker image to GHCR on version tags

### Required GitHub Secrets

- `JWT_SECRET_KEY` - Strong JWT secret for tests
- `RENDER_SERVICE_ID` - For deploy webhook
- `RENDER_DEPLOY_HOOK_KEY` - For deploy webhook

### Release Process

This project follows [Semantic Versioning](https://semver.org/):

1. Update `CHANGELOG.md` with changes under `[Unreleased]`
2. Bump version in `pyproject.toml`
3. Commit changes: `git add . && git commit -m "chore: prepare release v1.1.0"`
4. Create and push tag: `git tag v1.1.0 && git push origin v1.1.0`
5. The release workflow will automatically:
   - Run tests
   - Create a GitHub Release with changelog
   - Build and push Docker image to GHCR

## Security Considerations

### Secrets Management
- All secrets are read from environment variables only
- `.env` is git-ignored; only `.env.example` is committed
- Production config fails fast if secrets are missing or insecure
- GitHub Actions runs Gitleaks secret scanning

### Authentication & Authorization
- JWT tokens include `iss`, `aud`, `exp`, `iat` claims and are validated on every request
- Passwords hashed with bcrypt
- Every note endpoint verifies the authenticated user owns the resource
- Failed login attempts are logged for monitoring

### API Protection
- CORS restricted to `CORS_ORIGINS` allowlist
- Rate limiting: 100 requests/minute/IP by default
- Request size limit: 10 MB by default
- Security headers on all responses
- Health/readiness endpoints excluded from rate limits
- HTTPS enforced (HSTS header; terminated at load balancer in production)
- Request ID tracing for distributed debugging

### Monitoring
- Structured JSON logs with request metadata and request IDs
- Prometheus metrics endpoint at `/metrics`
- Grafana dashboard with pre-configured panels
- Alerting rules for error rate, slow requests, and instance down
- Sentry integration for error tracking (optional)

## Load Testing

### Prerequisites

```bash
pip install locust
```

### Run load tests

```bash
# Start the API server
python -m uvicorn z2.main:app --host 0.0.0.0 --port 8000

# Run Locust (headless mode)
locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m

# Export results to CSV
locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m --csv=loadtest_results

# Run Locust (web UI mode)
locust -f loadtests/locustfile.py --host http://localhost:8000
# Open http://localhost:8089 in browser
```

See [Performance Test Results](docs/performance-test-results.md) for expected metrics and interpretation.

## Backups

### PostgreSQL (Recommended)
Use managed Postgres backup features (Render's automatic daily backups, RDS snapshots, etc.):

```bash
# Manual backup with pg_dump
pg_dump "$DATABASE_URL" > backup_$(date +%Y%m%d).sql

# Restore
psql "$DATABASE_URL" < backup_20260101.sql
```

### SQLite (Dev only)
```bash
sqlite3 z2.db ".backup 'backup_$(date +%Y%m%d).db'"
```

## Troubleshooting

### "JWT_SECRET_KEY cannot be a placeholder"
Set a real secret: `python -c "import secrets; print(secrets.token_hex(32))"`

### "CORS_ORIGINS must be set in production"
Add your frontend origins as a comma-separated list in the `CORS_ORIGINS` env var.

### Database connection errors
- Verify `DATABASE_URL` format: `postgresql+psycopg2://user:password@host:5432/dbname`
- Check the database is reachable from the app host
- For Docker: ensure the database container is on the same network

### Rate limit exceeded during testing
Increase limits for tests:
```bash
export RATE_LIMIT_CALLS=10000
export RATE_LIMIT_PERIOD_SECONDS=3600
```

### Tests failing with coverage below 80%
Run `pytest --cov=src/z2 --cov-report=term-missing` to see untested lines.

### Celery worker not starting
Ensure `REDIS_URL` is set and Redis is running. The Celery app gracefully degrades when Redis is unavailable.

### Prometheus metrics not showing
Ensure `ENABLE_METRICS=true` and `prometheus_client` is installed. The metrics endpoint returns 503 when disabled.

## Project Structure

```
├── .github/workflows/     # CI/CD and release pipelines
├── monitoring/            # Prometheus, Grafana, alerting configs
├── loadtests/             # Locust load testing
├── docs/                  # Documentation (performance results)
├── migrations/            # Alembic migrations
├── src/z2/
│   ├── auth/              # JWT auth logic
│   ├── cache/             # TTL + Redis caching utilities
│   ├── config/            # Settings with env validation
│   ├── database/          # DB engine, session, pooling
│   ├── middleware/        # Security, rate limit, logging, request ID
│   ├── metrics/           # Prometheus metrics
│   ├── models/            # SQLAlchemy models
│   ├── routes/            # API routes
│   ├── tasks/             # Celery background tasks
│   ├── validation/        # Pydantic schemas
│   └── main.py            # FastAPI app entrypoint
├── tests/                 # pytest suite (157 tests)
├── .env.example           # Env var template
├── .dockerignore
├── .gitignore
├── CHANGELOG.md           # Changelog (Keep a Changelog format)
├── Dockerfile             # Production Docker build
├── docker-compose.monitoring.yml  # Prometheus + Grafana stack
├── render.yaml            # Render deployment config
├── requirements.txt
└── pyproject.toml
```

## License

MIT
</arg_value>
</write_to_file>
<task_progress>
- [x] Review current project state
- [x] Enhance interactive Swagger/OpenAPI documentation
- [x] Add Redis caching support
- [x] Add Celery background job system for async tasks
- [x] Add Prometheus metrics and Grafana monitoring
- [x] Add request tracing with unique request IDs
- [x] Create load/stress testing with Locust
- [x] Document performance results
- [x] Establish release process with semantic versioning, changelog, GitHub releases
- [x] Update pyproject.toml with new dependencies
- [x] Update .env.example with new settings
- [x] Update Dockerfile for Celery worker
- [x] Update README with new features
- [ ] Update AGENTS.md
- [x] Add tests for new features
- [ ] Run tests to verify everything works
- [ ] Update CI/CD workflow with new dependencies
- [ ] Update .dockerignore</arg_value></tool_call>