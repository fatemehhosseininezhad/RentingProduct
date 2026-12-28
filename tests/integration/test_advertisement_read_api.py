from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.presentation.api.dependencies import get_application
from rental_marketplace.presentation.api.main import app
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def advertisement_api(monkeypatch):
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
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, application
    app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_advertisement(application, title="Camera"):
    return application.create_advertisement.execute(
        uuid4(), title, "Lens kit", Money(1200, "IRT"), 7
    )


def test_list_returns_active_advertisements_with_flat_price_and_status(advertisement_api):
    client, application = advertisement_api
    active = create_advertisement(application, "Active camera")
    unavailable = create_advertisement(application, "Unavailable camera")
    application.set_advertisement_availability.execute(
        unavailable.id, unavailable.owner_id, False
    )

    response = client.get("/api/v1/advertisements")

    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data] == [str(active.id)]
    serialized = data[0].copy()
    response_created_at = datetime.fromisoformat(serialized.pop("created_at"))
    assert serialized == {
        "id": str(active.id),
        "owner_id": str(active.owner_id),
        "title": "Active camera",
        "description": "Lens kit",
        "daily_price_amount": 1200,
        "daily_price_currency": "IRT",
        "max_rental_days": 7,
        "status": "active",
    }
    assert response_created_at.replace(tzinfo=timezone.utc) == active.created_at


def test_retrieve_existing_unavailable_advertisement(advertisement_api):
    client, application = advertisement_api
    advertisement = create_advertisement(application)
    application.set_advertisement_availability.execute(
        advertisement.id, advertisement.owner_id, False
    )

    response = client.get(f"/api/v1/advertisements/{advertisement.id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(advertisement.id)
    assert response.json()["status"] == "unavailable"


def test_retrieve_missing_advertisement_returns_404(advertisement_api):
    client, _ = advertisement_api

    response = client.get(f"/api/v1/advertisements/{uuid4()}")

    assert response.status_code == 404


def test_invalid_advertisement_id_returns_422(advertisement_api):
    client, _ = advertisement_api

    response = client.get("/api/v1/advertisements/not-a-uuid")

    assert response.status_code == 422
