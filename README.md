# Standalone-Backend-API-with-Auth-Tests-and-Docs# Z2 · Standalone Backend API with Auth, Tests and Docs

Backend depth · 28-32h over 4-5 weeks · Prerequisites: Z1 basics

## Goal

Build a backend-only API (for example, a notes/tasks service) the right way: validation, JWT auth, a database, automated tests with at least 70% coverage, and OpenAPI docs.

## Why it stretches Zakir

This project directly fills one of Zakir’s biggest gaps: writing a serious server in isolation with production-minded structure.

## What you need first

- Z1 basics
- A database
- A test framework

## Requirements

1. CRUD resources with input validation.
2. JWT auth and protected routes.
3. A relational database with migrations.
4. Automated tests (unit + integration) with at least 70% coverage.
5. Auto-generated OpenAPI/Swagger docs.
6. Deployment-ready setup.

## How to build it, step by step

1. Design the resources and endpoints on paper.
2. Build CRUD with input checks.
3. Add JWT login and protect the routes.
4. Add a database with migrations.
5. Write unit and integration tests to reach 70% coverage.
6. Generate Swagger docs and deploy.

## Tools

Free/local tools used for this API:

- FastAPI
- PostgreSQL or SQLite for local testing
- pytest
- Swagger/OpenAPI

## Definition of Done

- [x] All endpoints documented in Swagger
- [x] Coverage at least 70%
- [x] Auth blocks unauthorized access
- [x] Deployment-ready setup included

## Stretch goals

- Rate limiting
- Role-based access control

## Run locally

```bash
python -m pip install -r requirements.txt
python -m uvicorn z2.main:app --reload
```

## Run tests

```bash
python -m pytest
```

## Database migrations

```bash
alembic upgrade head
```
