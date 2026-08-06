# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Redis distributed caching support with in-memory fallback
- Celery background job system for asynchronous tasks (email sending, cleanup)
- Prometheus metrics endpoint (`/metrics`) with request/database metrics
- Grafana monitoring stack with pre-configured dashboard
- Request ID middleware for distributed tracing (`X-Request-ID` header)
- Locust load testing configuration
- Performance test results documentation
- Custom OpenAPI schema with enhanced tags, security schemes, and server URLs
- Alerting rules for Prometheus (error rate, slow requests, instance down)

### Changed
- Enhanced API documentation with interactive Swagger/OpenAPI improvements
- Updated configuration with Redis, Celery, and monitoring settings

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