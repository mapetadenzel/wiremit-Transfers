import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Customer, Recipient


@pytest.fixture()
def client():
    # A throwaway in-memory SQLite database, so tests need no Docker or Postgres
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    with TestingSession() as db:
        db.add_all(
            [
                Customer(id=1, full_name="Test One", email="one@example.com"),
                Customer(id=2, full_name="Test Two", email="two@example.com"),
            ]
        )
        db.add_all(
            [
                Recipient(id=1, customer_id=1, full_name="Recipient One", account_number="A1"),
                Recipient(id=2, customer_id=2, full_name="Recipient Two", account_number="A2"),
            ]
        )
        db.commit()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()