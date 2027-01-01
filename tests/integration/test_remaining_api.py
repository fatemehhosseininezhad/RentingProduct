import base64
from datetime import date
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.advertisement.infrastructure.file_storage.local_file_storage import LocalFileStorage
from rental_marketplace.composition_root import build_application
from rental_marketplace.payment.application.dto.gateway_result import GatewayResultStatus
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import get_application, get_rental_application
from rental_marketplace.presentation.api.main import app
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def api(monkeypatch, tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    application = build_application(session, file_storage=LocalFileStorage(tmp_path))

    def override_application():
        try:
            yield application
            session.commit()
            application.outbox_processor.process_pending()
            session.commit()
        except Exception:
            session.rollback()
            application.file_storage.rollback()
            raise
        else:
            application.file_storage.commit()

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


def national_code(seed: int) -> str:
    digits = f"{seed:09d}"
    checksum = sum(int(digits[index]) * (10 - index) for index in range(9))
    remainder = checksum % 11
    return digits + str(remainder if remainder < 2 else 11 - remainder)


def create_user(application, seed: int) -> User:
    digits = f"{seed:09d}"
    account = f"{seed:022d}"
    check_digits = 98 - int(account + "182700") % 97
    return application.register_user.execute(
        first_name="API",
        last_name="User",
        email=Email(f"user{seed}@example.com"),
        phone_number=PhoneNumber(f"09{digits}"),
        national_code=NationalCode(national_code(seed)),
        address=Address("Iran", "Tehran", "Test Street", "1234567890"),
        iban=IBAN(f"IR{check_digits:02d}{account}"),
        password="valid-test-password",
    )


def headers(client, user: User):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": user.email.value, "password": "valid-test-password"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_ad(client, owner: User, title="Camera"):
    response = client.post(
        "/api/v1/advertisements",
        headers=headers(client, owner),
        json={
            "title": title,
            "description": "Lens kit",
            "daily_price_amount": 1200,
            "daily_price_currency": "IRT",
            "max_rental_days": 7,
        },
    )
    assert response.status_code == 201
    return response.json()


def rental_payload(advertisement_id: str):
    return {
        "advertisement_id": advertisement_id,
        "start_date": "2027-01-01",
        "end_date": "2027-01-04",
        "pickup_address": {
            "country": "Iran", "city": "Tehran", "street": "Pickup", "postal_code": "123"
        },
        "return_address": {
            "country": "Iran", "city": "Tehran", "street": "Return", "postal_code": "456"
        },
    }


def create_rental(client, renter: User, advertisement_id: str):
    return client.post(
        "/api/v1/rentals",
        headers=headers(client, renter),
        json=rental_payload(advertisement_id),
    )


def png_image():
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/r9sAAAAASUVORK5CYII="
    )


def test_advertisement_create_update_availability_and_owner_access(api):
    client, application = api
    owner = create_user(application, 101)
    other_user = create_user(application, 102)
    owner_headers = headers(client, owner)
    ad = create_ad(client, owner)

    assert ad["owner_id"] == str(owner.id)
    assert client.patch(
        f"/api/v1/advertisements/{ad['id']}",
        headers=headers(client, other_user),
        json={"title": "Changed"},
    ).status_code == 403
    changed = client.patch(
        f"/api/v1/advertisements/{ad['id']}",
        headers=owner_headers,
        json={"title": "Updated camera"},
    )
    assert changed.status_code == 200
    unavailable = client.patch(
        f"/api/v1/advertisements/{ad['id']}/availability",
        headers=owner_headers,
        json={"available": False},
    )
    assert unavailable.status_code == 200
    assert unavailable.json()["status"] == "unavailable"
    assert client.get("/api/v1/advertisements").json() == []
    assert [item["id"] for item in client.get(
        "/api/v1/users/me/advertisements", headers=owner_headers
    ).json()] == [ad["id"]]
    assert client.post(
        "/api/v1/advertisements",
        headers=owner_headers,
        json={
            "title": "Injected owner", "description": "No", "daily_price_amount": 10,
            "daily_price_currency": "IRT", "max_rental_days": 1,
            "owner_id": str(other_user.id),
        },
    ).status_code == 422


def test_advertisement_image_upload_retrieval_deletion_and_ownership(api):
    client, application = api
    owner = create_user(application, 111)
    other = create_user(application, 112)
    ad = create_ad(client, owner)
    owner_headers = headers(client, owner)
    other_headers = headers(client, other)
    files = [("files", ("camera.png", png_image(), "image/png"))]

    denied = client.post(
        f"/api/v1/advertisements/{ad['id']}/images", headers=other_headers, files=files
    )
    assert denied.status_code == 403
    uploaded = client.post(
        f"/api/v1/advertisements/{ad['id']}/images", headers=owner_headers, files=files
    )
    assert uploaded.status_code == 201
    image = uploaded.json()["images"][0]
    assert set(image) == {"id", "advertisement_id", "image_url", "position", "created_at"}
    assert "file_path" not in uploaded.text and "storage_key" not in uploaded.text

    fetched = client.get(image["image_url"])
    assert fetched.status_code == 200
    assert fetched.headers["content-type"] == "image/png"
    assert fetched.content == png_image()
    assert client.delete(
        f"/api/v1/advertisements/{ad['id']}/images/{image['id']}",
        headers=other_headers,
    ).status_code == 403
    deleted = client.delete(
        f"/api/v1/advertisements/{ad['id']}/images/{image['id']}",
        headers=owner_headers,
    )
    assert deleted.status_code == 200
    assert deleted.json()["images"] == []
    assert client.get(image["image_url"]).status_code == 404


def test_advertisement_image_limit_rejected(api):
    client, application = api
    owner = create_user(application, 121)
    ad = create_ad(client, owner)
    files = [
        ("files", (f"camera-{index}.png", b"unused", "image/png"))
        for index in range(6)
    ]

    response = client.post(
        f"/api/v1/advertisements/{ad['id']}/images",
        headers=headers(client, owner),
        files=files,
    )

    assert response.status_code == 422


def test_rental_read_scope_pagination_and_request_identity(api):
    client, application = api
    owner = create_user(application, 131)
    renter = create_user(application, 132)
    unrelated = create_user(application, 133)
    ad = create_ad(client, owner)
    rental = create_rental(client, renter, ad["id"])
    assert rental.status_code == 201
    rental_id = rental.json()["id"]
    owner_headers = headers(client, owner)
    renter_headers = headers(client, renter)

    assert client.get(f"/api/v1/rentals/{rental_id}", headers=owner_headers).status_code == 200
    assert client.get(f"/api/v1/rentals/{rental_id}", headers=headers(client, unrelated)).status_code == 403
    assert [item["id"] for item in client.get(
        "/api/v1/rentals/me", headers=owner_headers
    ).json()] == [rental_id]
    own = client.get("/api/v1/rentals/me", headers=renter_headers, params={"limit": 1})
    assert own.status_code == 200
    assert [item["id"] for item in own.json()] == [rental_id]
    injected = client.post(
        "/api/v1/rentals",
        headers=renter_headers,
        json={**rental_payload(ad["id"]), "renter_id": str(owner.id)},
    )
    assert injected.status_code == 422


def test_payment_creation_duplicate_access_and_receipt_return_payout_flow(api):
    client, application = api
    owner = create_user(application, 141)
    renter = create_user(application, 142)
    unrelated = create_user(application, 143)
    ad = create_ad(client, owner)
    rental = create_rental(client, renter, ad["id"]).json()
    renter_headers = headers(client, renter)
    owner_headers = headers(client, owner)
    payment_response = client.post(
        "/api/v1/payments", headers=renter_headers,
        json={"rental_id": rental["id"]},
    )
    assert payment_response.status_code == 201
    payment = payment_response.json()
    assert payment["payer_id"] == str(renter.id)
    assert client.post(
        "/api/v1/payments", headers=renter_headers,
        json={"rental_id": rental["id"]},
    ).status_code == 409
    assert client.post(
        "/api/v1/payments", headers=headers(client, unrelated),
        json={"rental_id": rental["id"]},
    ).status_code == 403
    assert client.get(f"/api/v1/payments/{payment['id']}", headers=owner_headers).status_code == 200
    assert client.get(
        f"/api/v1/payments/{payment['id']}", headers=headers(client, unrelated)
    ).status_code == 403
    assert len(client.get("/api/v1/payments/me", headers=renter_headers).json()) == 1

    application.payment_gateway.set_result(
        payment["gateway_authority"], GatewayResultStatus.SUCCEEDED,
        payment["amount"], f"transaction-{payment['id']}",
    )
    application.verify_payment.execute(payment["gateway_authority"])
    application.outbox_processor.process_pending()
    session = application.outbox_processor.repository.session
    session.commit()
    activated = client.post(
        f"/api/v1/rentals/{rental['id']}/confirm-receipt", headers=renter_headers
    )
    assert activated.status_code == 200
    assert activated.json()["status"] == "ACTIVE"
    returned = client.post(
        f"/api/v1/rentals/{rental['id']}/request-return", headers=renter_headers
    )
    assert returned.status_code == 200
    completed = client.post(
        f"/api/v1/rentals/{rental['id']}/confirm-return", headers=owner_headers
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"

    owner_payouts = client.get("/api/v1/payouts/me", headers=owner_headers)
    assert owner_payouts.status_code == 200
    assert len(owner_payouts.json()) == 1
    payout = owner_payouts.json()[0]
    assert payout["recipient_id"] == str(owner.id)
    assert client.get(f"/api/v1/payouts/{payout['id']}", headers=owner_headers).status_code == 200
    assert client.get(
        f"/api/v1/payouts/{payout['id']}", headers=renter_headers
    ).status_code == 403
    assert "recipient_iban" not in payout


def test_delivery_failure_creates_renter_refund_and_actions_enforce_roles(api):
    client, application = api
    owner = create_user(application, 151)
    renter = create_user(application, 152)
    ad = create_ad(client, owner)
    rental = create_rental(client, renter, ad["id"]).json()
    renter_headers = headers(client, renter)
    owner_headers = headers(client, owner)
    assert client.post(
        f"/api/v1/rentals/{rental['id']}/delivery-failed", headers=owner_headers
    ).status_code == 403
    payment = client.post(
        "/api/v1/payments", headers=renter_headers,
        json={"rental_id": rental["id"]},
    ).json()
    application.payment_gateway.set_result(
        payment["gateway_authority"], GatewayResultStatus.SUCCEEDED,
        payment["amount"], f"transaction-{payment['id']}",
    )
    application.verify_payment.execute(payment["gateway_authority"])
    application.outbox_processor.process_pending()
    application.outbox_processor.repository.session.commit()

    failed = client.post(
        f"/api/v1/rentals/{rental['id']}/delivery-failed", headers=renter_headers
    )
    assert failed.status_code == 200, failed.text
    assert failed.json()["status"] == "DELIVERY_FAILED"
    refunds = client.get("/api/v1/refunds/me", headers=renter_headers)
    assert refunds.status_code == 200
    assert len(refunds.json()) == 1
    assert refunds.json()[0]["payment_id"] == payment["id"]


def test_rental_lifecycle_rejects_invalid_transition(api):
    client, application = api
    owner = create_user(application, 161)
    renter = create_user(application, 162)
    ad = create_ad(client, owner)
    rental = create_rental(client, renter, ad["id"]).json()

    response = client.post(
        f"/api/v1/rentals/{rental['id']}/confirm-receipt",
        headers=headers(client, renter),
    )

    assert response.status_code == 409

