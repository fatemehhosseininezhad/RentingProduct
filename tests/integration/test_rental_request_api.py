from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.presentation.api.dependencies import get_application, get_rental_application
from rental_marketplace.presentation.api.main import app
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def rental_api(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    application = build_application(session)

    def override_application():
        try:
            yield application
            session.commit()
        except Exception:
            session.rollback()
            raise

    monkeypatch.setattr(
        "rental_marketplace.presentation.api.main.initialize_database", lambda: None
    )
    app.dependency_overrides[get_application] = override_application
    app.dependency_overrides[get_rental_application] = override_application
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, application
    app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_user(application, suffix: str):
    return application.register_user.execute(
        first_name="Test",
        last_name="Renter",
        email=Email(f"{suffix}@example.com"),
        phone_number=PhoneNumber("09123456780"),
        national_code=NationalCode("1234567891"),
        address=Address("Iran", "Tehran", "Street", "1234567890"),
        iban=IBAN("IR840629600000001003242000"),
        password="valid-test-password",
    )


def login_headers(client, email: str):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "valid-test-password"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_advertisement(application, *, available=True, max_days=7):
    advertisement = application.create_advertisement.execute(
        uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), max_days
    )
    if not available:
        application.set_advertisement_availability.execute(
            advertisement.id, advertisement.owner_id, False
        )
    return advertisement


def rental_payload(advertisement_id, **overrides):
    payload = {
        "advertisement_id": str(advertisement_id),
        "start_date": "2027-01-01",
        "end_date": "2027-01-04",
        "pickup_address": {
            "country": "Iran",
            "city": "Tehran",
            "street": "Pickup Street",
            "postal_code": "1234567890",
        },
        "return_address": {
            "country": "Iran",
            "city": "Tehran",
            "street": "Return Street",
            "postal_code": "1234567890",
        },
    }
    payload.update(overrides)
    return payload


def test_request_rental_returns_rental_and_authenticated_renter_id(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application)

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(advertisement.id),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["renter_id"] == str(renter.id)
    assert data["owner_id"] == str(advertisement.owner_id)
    assert data["advertisement_id"] == str(advertisement.id)
    assert data["period"] == {"start_date": "2027-01-01", "end_date": "2027-01-04"}
    assert data["daily_price_amount"] == 1200
    assert data["daily_price_currency"] == "IRT"
    assert data["total_price_amount"] == 3600
    assert data["total_price_currency"] == "IRT"
    assert data["status"] == "PENDING_PAYMENT"
    assert data["pickup_address"]["street"] == "Pickup Street"
    assert data["return_address"]["street"] == "Return Street"
    assert data["expires_at"]


def test_request_rental_requires_authentication(rental_api):
    client, application = rental_api
    advertisement = create_advertisement(application)

    response = client.post(
        "/api/v1/rentals", json=rental_payload(advertisement.id)
    )

    assert response.status_code == 401


def test_request_rental_rejects_renter_id_from_body(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application)

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(advertisement.id, renter_id=str(uuid4())),
    )

    assert response.status_code == 422


def test_request_rental_returns_404_for_missing_advertisement(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(uuid4()),
    )

    assert response.status_code == 404


def test_request_rental_returns_409_for_unavailable_advertisement(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application, available=False)

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(advertisement.id),
    )

    assert response.status_code == 409


def test_request_rental_returns_409_for_conflicting_reservation(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application)
    headers = login_headers(client, renter.email.value)

    first = client.post(
        "/api/v1/rentals",
        headers=headers,
        json=rental_payload(advertisement.id),
    )
    second = client.post(
        "/api/v1/rentals",
        headers=headers,
        json=rental_payload(advertisement.id),
    )

    assert first.status_code == 201
    assert second.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"start_date": "2027-01-04", "end_date": "2027-01-04"},
        {"start_date": "2027-01-05", "end_date": "2027-01-04"},
    ],
)
def test_request_rental_returns_422_for_invalid_period(rental_api, overrides):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application)

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(advertisement.id, **overrides),
    )

    assert response.status_code == 422


def test_request_rental_returns_422_when_period_exceeds_advertisement_limit(rental_api):
    client, application = rental_api
    renter = create_user(application, "09123456780")
    advertisement = create_advertisement(application, max_days=2)

    response = client.post(
        "/api/v1/rentals",
        headers=login_headers(client, renter.email.value),
        json=rental_payload(advertisement.id),
    )

    assert response.status_code == 422
