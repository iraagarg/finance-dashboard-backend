import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User, UserRole, UserStatus
from app.security import hash_password


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    db = TestSession()
    db.add(
        User(
            email="admin@test.com",
            hashed_password=hash_password("password12345"),
            full_name="Admin",
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
        )
    )
    db.add(
        User(
            email="analyst@test.com",
            hashed_password=hash_password("password12345"),
            full_name="Analyst",
            role=UserRole.ANALYST,
            status=UserStatus.ACTIVE,
        )
    )
    db.add(
        User(
            email="viewer@test.com",
            hashed_password=hash_password("password12345"),
            full_name="Viewer",
            role=UserRole.VIEWER,
            status=UserStatus.ACTIVE,
        )
    )
    db.add(
        User(
            email="inactive@test.com",
            hashed_password=hash_password("password12345"),
            full_name="Inactive",
            role=UserRole.VIEWER,
            status=UserStatus.INACTIVE,
        )
    )
    db.commit()
    db.close()

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
