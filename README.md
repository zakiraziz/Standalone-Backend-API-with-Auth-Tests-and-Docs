# Z2 · Standalone Backend API with Auth, Tests and Docs

A production-ready, standalone FastAPI backend for a notes service with JWT authentication, input validation, database migrations, automated tests, security hardening, and OpenAPI documentation.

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
- 📊 **Structured JSON logging** with request tracking and error monitoring (Sentry optional)
- 🏥 **Health/Readiness endpoints** with database connectivity checks
- 🗄️ **PostgreSQL-ready** with connection pooling, Alembic migrations, and query indexes
- 🚀 **CI/CD pipeline** - GitHub Actions with linting, tests on 3 Python versions, security scanning, Docker build, and deploy hooks
- 🐳 **Production Dockerfile** - Multi-stage build, non-root user, health check
- 📚 **Complete OpenAPI docs** at `/docs`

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
| Monitoring | Sentry SDK (optional) |
| Deploy | Docker, Render |

## Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL (optional, SQLite works for local)
- Docker (optional)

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
pip install -e .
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

**Production security rules enforced automatically:**
- `JWT_SECRET_KEY` must be set and not a placeholder
- `CORS_ORIGINS` must contain at least one origin
- `DEBUG` must be false
- `APP_ENV` must be `production`

## Running Tests

```bash
# Install dev dependencies
pip install -r requirements.txt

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

### Required GitHub Secrets

- `JWT_SECRET_KEY` - Strong JWT secret for tests
- `RENDER_SERVICE_ID` - For deploy webhook
- `RENDER_DEPLOY_HOOK_KEY` - For deploy webhook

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

### Monitoring
- Structured JSON logs with request metadata
- Sentry integration for error tracking (optional)
- Request duration and status code logging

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

## Project Structure

```
├── .github/workflows/     # CI/CD pipeline
├── migrations/            # Alembic migrations
├── src/z2/
│   ├── auth/              # JWT auth logic
│   ├── cache/             # TTL caching utilities
│   ├── config/            # Settings with env validation
│   ├── database/          # DB engine, session, pooling
│   ├── middleware/        # Security, rate limit, logging
│   ├── models/            # SQLAlchemy models
│   ├── routes/            # API routes
│   ├── validation/        # Pydantic schemas
│   └── main.py            # FastAPI app entrypoint
├── tests/                 # pytest suite
├── .env.example           # Env var template
├── .dockerignore
├── .gitignore
├── Dockerfile             # Production Docker build
├── render.yaml            # Render deployment config
├── requirements.txt
└── pyproject.toml
```

## License

MIT