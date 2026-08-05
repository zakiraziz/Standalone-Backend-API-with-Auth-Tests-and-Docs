from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

engine = None
SessionLocal = None


def init_database(database_url: str) -> None:
    global engine, SessionLocal
    engine = create_engine(database_url, pool_pre_ping=True, future=True)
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