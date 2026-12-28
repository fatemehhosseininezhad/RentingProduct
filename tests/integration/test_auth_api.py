from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models import UserModel
from rental_marketplace.identity.infrastructure.security.jwt_access_token_service import (
    JWTAccessTokenService,
)
from rental_marketplace.presentation.api.dependencies import (
    get_application,
    get_current_user,
)
from rental_marketplace.presentation.api.routers.auth import router as auth_router
from rental_marketplace.presentation.api.routers.users import router as users_router
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base

JWT_SECRET = "test-jwt-secret-with-at-least-32-characters"


@pytest.fixture
def auth_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    tokens = JWTAccessTokenService(secret_key=JWT_SECRET)
    application = build_application(session, access_token_service=tokens)
    test_app = FastAPI()
    test_app.include_router(users_router)
    test_app.include_router(auth_router)

    @test_app.get("/protected")
    def protected(user: Annotated[User, Depends(get_current_user)]):
        return {"id": str(user.id)}

    def override_application():
        try:
            yield application
            session.commit()
        except Exception:
            session.rollback()
            raise

    test_app.dependency_overrides[get_application] = override_application
    with TestClient(test_app, raise_server_exceptions=False) as client:
        yield client, session, tokens
    test_app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register_user(client):
    response = client.post(
        "/api/v1/users",
        json={
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada@example.com",
            "phone_number": "09123456789",
            "national_code": "1234567891",
            "password": "correct-password",
            "address": {
                "country": "Iran",
                "city": "Tehran",
                "street": "Street",
                "postal_code": "1234567890",
            },
            "iban": "IR840629600000001003242000",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_login_issues_token_and_authenticated_user_is_loaded(auth_client):
    client, _, _ = auth_client
    registered = register_user(client)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ADA@example.com", "password": "correct-password"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert set(response.json()) == {"access_token", "token_type"}
    protected = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {response.json()['access_token']}"},
    )
    assert protected.status_code == 200
    assert protected.json() == {"id": registered["id"]}
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {response.json()['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == registered["id"]
    assert "national_code" not in me.json()
    assert "iban" not in me.json()


@pytest.mark.parametrize(
    "email,password",
    [("ada@example.com", "wrong-password"), ("unknown@example.com", "wrong-password")],
)
def test_login_rejects_bad_credentials(auth_client, email, password):
    client, _, _ = auth_client
    register_user(client)

    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_inactive_user_cannot_login(auth_client):
    client, session, _ = auth_client
    registered = register_user(client)
    stored = session.get(UserModel, UUID(registered["id"]))
    stored.is_active = False
    session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "correct-password"},
    )

    assert response.status_code == 401


def test_invalid_expired_and_missing_tokens_return_401(auth_client):
    client, _, _ = auth_client
    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "iat": datetime.now(timezone.utc) - timedelta(minutes=10),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        JWT_SECRET,
        algorithm="HS256",
    )

    invalid_response = client.get(
        "/protected", headers={"Authorization": "Bearer invalid.token.value"}
    )
    expired_response = client.get(
        "/protected", headers={"Authorization": f"Bearer {expired}"}
    )
    missing_response = client.get("/protected")
    me_missing = client.get("/api/v1/auth/me")
    me_invalid = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.value"}
    )

    assert invalid_response.status_code == 401
    assert expired_response.status_code == 401
    assert missing_response.status_code == 401
    assert me_missing.status_code == 401
    assert me_invalid.status_code == 401
    assert missing_response.headers["www-authenticate"] == "Bearer"
