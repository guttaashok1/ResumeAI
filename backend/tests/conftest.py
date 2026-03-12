"""Pytest fixtures shared across all tests."""
import os

# Force test environment — use SQLite and all mocks
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("USE_MOCK_CLAUDE", "true")
os.environ.setdefault("USE_MOCK_EMAIL", "true")
os.environ.setdefault("USE_MOCK_STRIPE", "true")
os.environ.setdefault("USE_MOCK_JOBS", "true")
os.environ.setdefault("USE_MOCK_STORAGE", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-testing-only")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_test_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test.db"):
        os.remove("./test.db")


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db):
    from app.models.user import User
    from app.utils.auth import hash_password

    user = User(
        email="test@example.com",
        password_hash=hash_password("TestPassword123"),
        full_name="Test User",
        email_verified=True,
        subscription_tier="free",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    yield user
    db.delete(user)
    db.commit()


@pytest.fixture
def auth_headers(client, test_user):
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "TestPassword123",
    })
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def pro_user(db):
    from app.models.user import User
    from app.utils.auth import hash_password

    user = User(
        email="pro@example.com",
        password_hash=hash_password("ProPassword123"),
        full_name="Pro User",
        email_verified=True,
        subscription_tier="pro",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    yield user
    db.delete(user)
    db.commit()
