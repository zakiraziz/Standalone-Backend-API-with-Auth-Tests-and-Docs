import os
import sys
from datetime import timedelta

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing-only-42-char-min")
os.environ.setdefault("CORS_ORIGINS", "http://testserver")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("RATE_LIMIT_CALLS", "10000")
os.environ.setdefault("RATE_LIMIT_PERIOD_SECONDS", "3600")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from fastapi.testclient import TestClient
from passlib.context import CryptContext
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from z2.auth import create_access_token
from z2.database import Base, get_db_session
from z2.main import app
from z2.models.user import User

SQLALCHEMY_TEST_URL = "sqlite:///./test_z2.db"

_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=_engine)


@pytest.fixture
def client(db_session):
    def get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db_session] = get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def registered_user(db_session):
    user = User(username="testuser", email="test@example.com", hashed_password=pwd_context.hash("Testpass1"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_token(registered_user):
    return create_access_token(data={"sub": str(registered_user.id), "username": registered_user.username})


@pytest.fixture
def auth_headers(registered_user):
    token = create_access_token(data={"sub": str(registered_user.id), "username": registered_user.username})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def expired_token(registered_user):
    return create_access_token(
        data={"sub": str(registered_user.id), "username": registered_user.username},
        expires_delta=timedelta(seconds=-1),
    )


@pytest.fixture
def other_user_headers(db_session):
    """Headers for a different user to test authorization boundaries."""
    user = User(username="otheruser", email="other@example.com", hashed_password=pwd_context.hash("Testpass1"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token(data={"sub": str(user.id), "username": user.username})
    return {"Authorization": f"Bearer {token}"}


def pytest_sessionfinish(session, exitstatus):
    _engine.dispose()
    db_file = "test_z2.db"
    if os.path.exists(db_file):
        os.remove(db_file)