# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **31/31 security verification tests** — clean DB fixture, unique users, ownership isolation, no-secrets-in-git checks
- **3 disaster-recovery tests** — backup → restore → verify users/notes intact
- **Production Docker Compose stack** (`docker-compose.prod.yml`) — PostgreSQL, Redis, API, Celery, Prometheus, Grafana
- **Caddy HTTPS configuration** — automatic Let's Encrypt, security headers, reverse proxy
- **Database backup scripts** for Linux (`backup.sh`) and Windows (`backup.ps1`) with 7-day retention
- **Comprehensive deployment guide** (`docs/DEPLOYMENT.md`) — setup, scaling, troubleshooting, security checklist
- **Professional landing page** with features, security highlights, and CTAs
- Backend serves frontend static files in production

### Added (continued)
- Redis distributed caching support with in-memory fallback
- Celery background job system for asynchronous tasks
- Prometheus metrics endpoint (`/metrics`) with request/database metrics
- Grafana monitoring stack with pre-configured dashboard
- Request ID middleware for distributed tracing (`X-Request-ID` header)
- Locust load testing configuration
- Performance test results documentation
- Custom OpenAPI schema with enhanced tags, security schemes, and server URLs
- Alerting rules for Prometheus (error rate, slow requests, instance down)
- **Complete React frontend** with authentication, dashboard, notes CRUD, boards, settings, notifications, responsive design, accessibility
- Multi-stage Docker build that compiles frontend and serves with backend

### Fixed
- Security verification tests now use unique users and fresh DB per module to eliminate state-dependent failures
- Disaster recovery tests handle Windows file-locking by disposing the DB connection before simulating loss
- CORS test now verifies middleware presence regardless of configured origins

### Changed
- Enhanced API documentation with interactive Swagger/OpenAPI improvements
- Updated configuration with Redis, Celery, and monitoring settings
- Dockerfile now builds and serves the frontend SPA

## [1.0.0] - 2026-08-06

### Added
- JWT authentication with register/login endpoints
- Notes CRUD API with ownership-based authorization
- Input validation with Pydantic schemas
- Security headers (HSTS, X-Frame-Options, CSP, Permissions-Policy)
- CORS restricted to trusted origins
- Rate limiting with sliding window
- Request size limits (10 MB default)
- Structured JSON logging with request tracking
- Sentry error tracking integration
- Health/readiness endpoints with database connectivity checks
- PostgreSQL connection pooling
- Alembic database migrations
- CI/CD pipeline with GitHub Actions
- Production Dockerfile with non-root user
- Render deployment configuration
- Comprehensive README documentation
- 102 automated tests with 85%+ coverage

### Security
- JWT tokens include `iss` and `aud` claims validated on every request
- Production config fails fast on insecure secrets or missing CORS origins
- Passwords hashed with bcrypt
- Failed login attempts logged for monitoring
- Gitleaks secret scanning in CI

## [0.1.0] - Initial Development

### Added
- Initial FastAPI application structure
- Basic auth and notes endpoints
- SQLite database support
- Basic test suite