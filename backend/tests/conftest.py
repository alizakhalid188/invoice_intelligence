import os

# Provide the required settings before the app modules import.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, get_db
from app.main import app


COMPANY_ONBOARD_PAYLOAD = {
    "company_name": "Acme Finance Ltd",
    "contact_name": "Alex Auditor",
    "email": "finance@acme.example",
    "password": "Password123",
    "industry": "Manufacturing",
    "country": "Kenya",
    "monthly_invoice_volume": "101-500",
}


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def onboard_company(client, **overrides) -> dict:
    payload = {**COMPANY_ONBOARD_PAYLOAD, **overrides}

    response = client.post("/api/auth/onboard", json=payload)
    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture()
def onboarded_company(client):
    return onboard_company(client)


@pytest.fixture()
def second_company(client):
    return onboard_company(
        client,
        company_name="Beta Corp",
        contact_name="Beta Owner",
        email="finance@beta.example",
    )
