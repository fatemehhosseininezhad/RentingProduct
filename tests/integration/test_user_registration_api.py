from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models import UserModel
from rental_marketplace.identity.application.use_cases.register_user import RegisterUser
from rental_marketplace.presentation.api.dependencies import get_application
from rental_marketplace.presentation.api.main import app
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def api_client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = session_factory()

    def override_application():
        try:
            yield build_application(session)
            session.commit()
        except Exception:
            session.rollback()
            raise

    monkeypatch.setattr(
        "rental_marketplace.presentation.api.main.initialize_database", lambda: None
    )
    app.dependency_overrides[get_application] = override_application
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, session
    app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def user_payload(**overrides):
    payload = {
        "first_name": "Fatemeh",
        "last_name": "Hosseininejhad",
        "email": "user@example.com",
        "phone_number": "09123456789",
        "national_code": "1234567891",
        "password": "correct-horse-battery-staple",
        "address": {
            "country": "Iran",
            "city": "Tehran",
            "street": "Example Street",
            "postal_code": "1234567890",
        },
        "iban": "IR840629600000001003242000",
    }
    payload.update(overrides)
    return payload


def test_registration_returns_public_fields_and_persists_user(api_client):
    client, session = api_client
    payload = user_payload()

    response = client.post("/api/v1/users", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert set(data) == {
        "id", "first_name", "last_name", "email", "phone_number",
        "is_active", "created_at",
    }
    assert data["first_name"] == payload["first_name"]
    assert data["email"] == payload["email"]
    assert data["is_active"] is True
    assert payload["national_code"] not in response.text
    assert payload["iban"] not in response.text
    assert payload["password"] not in response.text
    stored = session.get(UserModel, UUID(data["id"]))
    assert stored is not None
    assert stored.password_hash != payload["password"]
    assert stored.password_hash.startswith("$argon2")


@pytest.mark.parametrize(
    "field,value",
    [
        ("email", "not-an-email"),
        ("phone_number", "12345"),
        ("national_code", "0000000000"),
        ("iban", "IR000000000000000000000000"),
    ],
)
def test_invalid_domain_values_return_422(api_client, field, value):
    client, _ = api_client

    response = client.post("/api/v1/users", json=user_payload(**{field: value}))

    assert response.status_code == 422


def test_duplicate_phone_number_returns_409(api_client):
    client, _ = api_client
    client.post("/api/v1/users", json=user_payload())

    response = client.post(
        "/api/v1/users",
        json=user_payload(email="other@example.com", national_code="0000000019"),
    )

    assert response.status_code == 409


def test_duplicate_national_code_returns_409(api_client):
    client, _ = api_client
    client.post("/api/v1/users", json=user_payload())

    response = client.post(
        "/api/v1/users",
        json=user_payload(email="other@example.com", phone_number="09123456780"),
    )

    assert response.status_code == 409


def test_unexpected_error_returns_generic_500_without_internal_details(api_client, monkeypatch):
    client, _ = api_client

    def fail_registration(*args, **kwargs):
        raise RuntimeError("database credential detail")

    monkeypatch.setattr(RegisterUser, "execute", fail_registration)
    response = client.post("/api/v1/users", json=user_payload())

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "database credential detail" not in response.text
