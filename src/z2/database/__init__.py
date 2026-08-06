from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

engine = None
SessionLocal = None


def init_database(database_url: str) -> None:
    """Initialize the database engine with connection pooling.

    For PostgreSQL, configurable connection pool size and overflow are used.
    For SQLite, a smaller in-memory style pool is used since it's single-writer.
    """
    global engine, SessionLocal

    is_sqlite = database_url.startswith("sqlite")

    if is_sqlite:
        engine = create_engine(
            database_url,
            pool_pre_ping=True,
            future=True,
            connect_args={"check_same_thread": False},
        )
    else:
        from z2.config import settings

        engine = create_engine(
            database_url,
            pool_pre_ping=True,
            future=True,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle,
        )

    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db_session():
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def create_all_tables() -> None:
    if engine is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    Base.metadata.create_all(bind=engine)


def dispose_database() -> None:
    global engine, SessionLocal
    if engine is not None:
        engine.dispose()
    engine = None
    SessionLocal = None


def get_engine():
    """Return the engine or raise if not initialized. Useful for health checks."""
    if engine is None:
        raise RuntimeError("Database not initialized")
    return engine