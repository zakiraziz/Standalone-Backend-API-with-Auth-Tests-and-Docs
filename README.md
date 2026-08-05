# Z2 · Standalone Backend API with Auth, Tests and Docs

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
python -m pip install -e .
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

## Deployment

This project is ready to deploy with Render or Docker.

### Render

Render uses `render.yaml` in the repository root to configure:
- a Python web service (`z2-api`)
- a managed PostgreSQL database (`z2-postgres`)
- environment variables for `DATABASE_URL`, `JWT_SECRET_KEY`, and `JWT_ALGORITHM`

To deploy on Render:
1. Push the repository to GitHub.
2. Create a new Render service and connect the GitHub repository.
3. Render will use `render.yaml` automatically to build and deploy the app.
4. Verify the service is healthy by visiting `/` and `/docs`.

### Docker

To validate the Dockerfile locally, run:

```bash
docker build -t z2-api .
```

To run the container locally:

```bash
docker run -e DATABASE_URL="postgres://user:pass@host/db" -e JWT_SECRET_KEY="your-secret" -p 8000:8000 z2-api
```

### GitHub / Render deployment checklist

- [ ] Push the repository to GitHub
- [ ] Confirm `render.yaml` is present at the repository root
- [ ] Confirm `alembic.ini` and `migrations/` are included in source control
- [ ] Create a Render web service and a managed PostgreSQL database
- [ ] Verify Render build logs complete successfully
- [ ] Verify `DATABASE_URL` is set by Render from the managed database
- [ ] Verify `JWT_SECRET_KEY` is set securely in Render
- [ ] Confirm the app is reachable at `/`
- [ ] Confirm OpenAPI docs are accessible at `/docs`
- [ ] Confirm protected API routes return `401` when unauthorized

## API overview

The API exposes user registration and login, plus protected note CRUD endpoints for an authenticated user.

## API endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST   | `/auth/register` | Register a new user | No |
| POST   | `/auth/login` | Obtain a JWT token | No |
| POST   | `/notes/` | Create a note | Yes |
| GET    | `/notes/` | List all user notes | Yes |
| GET    | `/notes/{id}` | Get a single note | Yes |
| PUT    | `/notes/{id}` | Update a note | Yes |
| DELETE | `/notes/{id}` | Delete a note | Yes |

### Swagger UI

Once the server is running, visit:

- **Interactive docs**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Project structure

```text
src/z2/
├── auth/              # JWT helpers and authentication dependencies
├── config/            # Settings
├── database/          # SQLAlchemy engine and session management
├── models/            # User and Note ORM models
├── routes/            # Auth and note route handlers
├── validation/        # Pydantic request/response schemas
└── main.py            # FastAPI app entry point

tests/                 # Unit and integration tests
migrations/            # Alembic migrations
```
