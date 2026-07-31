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

## Environment

- Python 3.10+
- PostgreSQL for production, SQLite for testing
- Tests use SQLite in-memory or file-based (`test_z2.db`)
- JWT secret key via `JWT_SECRET_KEY` env var
- Database URL via `DATABASE_URL` env var