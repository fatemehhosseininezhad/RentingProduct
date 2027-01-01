from datetime import datetime, timezone
import base64
import asyncio
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.advertisement.infrastructure.file_storage.local_file_storage import LocalFileStorage
from rental_marketplace.presentation.api.dependencies import get_application
from rental_marketplace.presentation.api.main import app
from rental_marketplace.presentation.api.routers.advertisements import (
    upload_advertisement_images,
)
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def advertisement_api(monkeypatch, tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    application = build_application(session, file_storage=LocalFileStorage(tmp_path))

    def override_application():
        try:
            yield application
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


def authenticate(client, email, phone, national_code):
    seed = int("".join(character for character in phone if character.isdigit())[-8:])
    account = f"{seed:022d}"
    check_digits = 98 - int(account + "182700") % 97
    registration = client.post(
        "/api/v1/users",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": email,
            "phone_number": phone,
            "national_code": national_code,
            "password": "valid-test-password",
            "address": {
                "country": "Iran",
                "city": "Tehran",
                "street": "Street",
                "postal_code": "1234567890",
            },
            "iban": f"IR{check_digits:02d}{account}",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "valid-test-password"},
    )
    assert login.status_code == 200
    return registration.json()["id"], {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }


def advertisement_payload(**overrides):
    payload = {
        "title": "Camera",
        "description": "Lens kit",
        "daily_price_amount": 1200,
        "daily_price_currency": "IRT",
        "max_rental_days": 7,
    }
    payload.update(overrides)
    return payload


def png_image() -> bytes:
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/r9sAAAAASUVORK5CYII="
    )


def upload_images(client, advertisement_id, headers, count=1, content=None, content_type="image/png"):
    content = png_image() if content is None else content
    return client.post(
        f"/api/v1/advertisements/{advertisement_id}/images",
        headers=headers,
        files=[("files", (f"image-{index}.png", content, content_type)) for index in range(count)],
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
        "images": [],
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


def test_authenticated_owner_can_create_advertisement(advertisement_api):
    client, _ = advertisement_api
    owner_id, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )

    response = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    )

    assert response.status_code == 201
    assert response.json()["owner_id"] == owner_id
    assert response.json()["daily_price_amount"] == 1200
    assert response.json()["daily_price_currency"] == "IRT"


def test_advertisement_creation_requires_auth_and_rejects_client_owner_id(
    advertisement_api,
):
    client, _ = advertisement_api
    unauthenticated = client.post(
        "/api/v1/advertisements", json=advertisement_payload()
    )
    owner_id, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    forged_owner = client.post(
        "/api/v1/advertisements",
        json=advertisement_payload(owner_id=str(owner_id)),
        headers=headers,
    )

    assert unauthenticated.status_code == 401
    assert forged_owner.status_code == 422


def test_owner_can_update_advertisement(advertisement_api):
    client, _ = advertisement_api
    owner_id, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    response = client.patch(
        f"/api/v1/advertisements/{created['id']}",
        json={"title": "Updated camera", "daily_price_amount": 1800},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["owner_id"] == owner_id
    assert response.json()["title"] == "Updated camera"
    assert response.json()["daily_price_amount"] == 1800


def test_another_user_cannot_update_advertisement(advertisement_api):
    client, _ = advertisement_api
    _, owner_headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    created = client.post(
        "/api/v1/advertisements",
        json=advertisement_payload(),
        headers=owner_headers,
    ).json()
    _, other_headers = authenticate(
        client, "other@example.com", "09123456782", "0000000019"
    )

    response = client.patch(
        f"/api/v1/advertisements/{created['id']}",
        json={"title": "Stolen listing"},
        headers=other_headers,
    )

    assert response.status_code == 403


def test_owner_can_change_availability_and_another_user_cannot(advertisement_api):
    client, _ = advertisement_api
    owner_id, owner_headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    created = client.post(
        "/api/v1/advertisements",
        json=advertisement_payload(),
        headers=owner_headers,
    ).json()
    unavailable = client.patch(
        f"/api/v1/advertisements/{created['id']}/availability",
        json={"available": False},
        headers=owner_headers,
    )
    _, other_headers = authenticate(
        client, "other@example.com", "09123456782", "0000000019"
    )
    unauthorized = client.patch(
        f"/api/v1/advertisements/{created['id']}/availability",
        json={"available": True},
        headers=other_headers,
    )

    assert unavailable.status_code == 200
    assert unavailable.json()["status"] == "unavailable"
    assert unavailable.json()["owner_id"] == owner_id
    assert unauthorized.status_code == 403


def test_write_routes_return_404_or_422_for_invalid_requests(advertisement_api):
    client, _ = advertisement_api
    _, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )

    missing = client.patch(
        f"/api/v1/advertisements/{uuid4()}",
        json={"title": "Not found"},
        headers=headers,
    )
    invalid_create = client.post(
        "/api/v1/advertisements",
        json=advertisement_payload(daily_price_amount=-1),
        headers=headers,
    )
    invalid_update = client.patch(
        f"/api/v1/advertisements/{uuid4()}",
        json={"daily_price_amount": -1},
        headers=headers,
    )

    assert missing.status_code == 404
    assert invalid_create.status_code == 422
    assert invalid_update.status_code == 422


def test_title_search_is_partial_case_insensitive_and_excludes_inactive(
    advertisement_api,
):
    client, application = advertisement_api
    first = application.create_advertisement.execute(
        uuid4(), "Mirrorless Camera", "Lens", Money(1200, "IRT"), 7
    )
    second = application.create_advertisement.execute(
        uuid4(), "CAMERA tripod", "Tripod", Money(900, "IRT"), 3
    )
    inactive = application.create_advertisement.execute(
        uuid4(), "Camera bag", "Bag", Money(500, "IRT"), 2
    )
    application.set_advertisement_availability.execute(
        inactive.id, inactive.owner_id, False
    )

    response = client.get("/api/v1/advertisements", params={"title": "camera"})

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [str(second.id), str(first.id)]


def test_empty_title_returns_all_active_ads_and_unmatched_title_returns_empty(
    advertisement_api,
):
    client, application = advertisement_api
    first = application.create_advertisement.execute(
        uuid4(), "Camera", "Lens", Money(1200, "IRT"), 7
    )
    second = application.create_advertisement.execute(
        uuid4(), "Tripod", "Stand", Money(900, "IRT"), 3
    )

    all_active = client.get("/api/v1/advertisements", params={"title": ""})
    no_matches = client.get(
        "/api/v1/advertisements", params={"title": "unmatched title"}
    )

    assert {item["id"] for item in all_active.json()} == {
        str(first.id), str(second.id)
    }
    assert no_matches.status_code == 200
    assert no_matches.json() == []


def test_current_user_advertisements_include_inactive_and_exclude_other_owners(
    advertisement_api,
):
    client, application = advertisement_api
    owner_id, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    active = application.create_advertisement.execute(
        UUID(owner_id), "Active camera", "Lens", Money(1200, "IRT"), 7
    )
    inactive = application.create_advertisement.execute(
        UUID(owner_id), "Inactive tripod", "Stand", Money(900, "IRT"), 3
    )
    application.set_advertisement_availability.execute(
        inactive.id, UUID(owner_id), False
    )
    other_id, _ = authenticate(
        client, "other@example.com", "09123456782", "0000000019"
    )
    other_ad = application.create_advertisement.execute(
        UUID(other_id), "Other owner item", "Item", Money(500, "IRT"), 2
    )

    response = client.get("/api/v1/users/me/advertisements", headers=headers)

    assert response.status_code == 200
    items = response.json()
    assert {item["id"] for item in items} == {str(active.id), str(inactive.id)}
    assert {item["status"] for item in items} == {"active", "unavailable"}
    assert str(other_ad.id) not in {item["id"] for item in items}


def test_current_user_advertisements_returns_empty_and_requires_auth(
    advertisement_api,
):
    client, _ = advertisement_api
    _, headers = authenticate(
        client, "empty@example.com", "09123456783", "0000000019"
    )
    authenticated = client.get(
        "/api/v1/users/me/advertisements", headers=headers
    )
    unauthenticated = client.get("/api/v1/users/me/advertisements")

    assert authenticated.status_code == 200
    assert authenticated.json() == []
    assert unauthenticated.status_code == 401


def test_upload_multiple_images_and_include_image_metadata_in_advertisement_response(
    advertisement_api,
):
    client, _ = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    response = upload_images(client, created["id"], headers, count=2)

    assert response.status_code == 201
    images = response.json()["images"]
    assert len(images) == 2
    assert [image["position"] for image in images] == [0, 1]
    assert all(image["advertisement_id"] == created["id"] for image in images)
    assert all("image_url" in image and "file_path" not in image for image in images)
    assert client.get(f"/api/v1/advertisements/{created['id']}").json()["images"] == images


@pytest.mark.parametrize(
    ("content", "content_type"),
    [
        (b"\xff\xd8\xffimage", "image/jpeg"),
        (png_image(), "image/png"),
        (b"RIFF\x00\x00\x00\x00WEBPdata", "image/webp"),
    ],
)
def test_upload_accepts_supported_image_formats(
    advertisement_api, content, content_type
):
    client, _ = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    response = upload_images(
        client, created["id"], headers, content=content, content_type=content_type
    )

    assert response.status_code == 201
    image = response.json()["images"][0]
    retrieved = client.get(image["image_url"])
    assert retrieved.status_code == 200
    assert retrieved.content == content
    assert retrieved.headers["content-type"] == content_type
    assert "file_path" not in image


def test_image_upload_rejects_excess_count_unsupported_type_and_oversized_file(
    advertisement_api,
):
    client, application = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    too_many = upload_images(client, created["id"], headers, count=6)
    unsupported = upload_images(
        client, created["id"], headers, content=b"GIF89a", content_type="image/gif"
    )
    oversized = upload_images(
        client,
        created["id"],
        headers,
        content=b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024),
    )

    assert too_many.status_code == 422
    assert unsupported.status_code == 415
    assert oversized.status_code == 413
    assert list(application.file_storage.root.iterdir()) == []


def test_upload_preflight_rejects_count_and_owner_before_reading_files(advertisement_api):
    _, application = advertisement_api
    owner_id = uuid4()
    advertisement = application.create_advertisement.execute(
        owner_id, "Camera", "Lens kit", Money(1200, "IRT"), 7
    )

    class UnreadFile:
        content_type = "image/png"

        def __init__(self):
            self.read_calls = 0

        async def read(self, size):
            self.read_calls += 1
            return png_image()

    too_many_files = [UnreadFile() for _ in range(6)]
    with pytest.raises(HTTPException) as count_error:
        asyncio.run(
            upload_advertisement_images(
                advertisement.id,
                too_many_files,
                SimpleNamespace(id=owner_id),
                application.upload_advertisement_images,
            )
        )
    unauthorized_file = UnreadFile()
    with pytest.raises(HTTPException) as owner_error:
        asyncio.run(
            upload_advertisement_images(
                advertisement.id,
                [unauthorized_file],
                SimpleNamespace(id=uuid4()),
                application.upload_advertisement_images,
            )
        )

    assert count_error.value.status_code == 422
    assert owner_error.value.status_code == 403
    assert all(file.read_calls == 0 for file in too_many_files)
    assert unauthorized_file.read_calls == 0


def test_upload_preflight_counts_images_already_attached(advertisement_api):
    client, application = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    accepted = upload_images(client, created["id"], headers, count=5)
    rejected = upload_images(client, created["id"], headers)

    assert accepted.status_code == 201
    assert rejected.status_code == 422
    assert len(application.get_advertisement.execute(UUID(created["id"])).images) == 5


def test_only_advertisement_owner_can_upload_or_delete_images(advertisement_api):
    client, _ = advertisement_api
    _, owner_headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=owner_headers
    ).json()
    image = upload_images(client, created["id"], owner_headers).json()["images"][0]
    _, other_headers = authenticate(
        client, "other@example.com", "09123456782", "0000000019"
    )

    upload = upload_images(client, created["id"], other_headers)
    deletion = client.delete(
        f"/api/v1/advertisements/{created['id']}/images/{image['id']}",
        headers=other_headers,
    )

    assert upload.status_code == 403
    assert deletion.status_code == 403


def test_delete_removes_image_metadata_and_physical_file(advertisement_api):
    client, application = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()
    image = upload_images(client, created["id"], headers).json()["images"][0]
    storage_key = application.get_advertisement.execute(UUID(created["id"])).images[0].storage_key
    assert application.file_storage.read(storage_key)[0] == png_image()

    response = client.delete(
        f"/api/v1/advertisements/{created['id']}/images/{image['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["images"] == []
    with pytest.raises(FileNotFoundError):
        application.file_storage.read(storage_key)
    assert application.get_advertisement.execute(UUID(created["id"])).images == ()


def test_missing_image_metadata_and_file_return_404(advertisement_api):
    client, application = advertisement_api
    owner_id, headers = authenticate(
        client, "owner@example.com", "09123456781", "1234567891"
    )
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()
    missing_metadata = client.get(
        f"/api/v1/advertisements/{created['id']}/images/{uuid4()}"
    )
    image = upload_images(client, created["id"], headers).json()["images"][0]
    storage_key = application.get_advertisement.execute(UUID(created["id"])).images[0].storage_key
    application.file_storage.discard(storage_key)
    missing_file = client.get(image["image_url"])

    assert missing_metadata.status_code == 404
    assert missing_file.status_code == 404


def test_storage_failure_cleans_prior_files_and_leaves_no_image_records(advertisement_api, tmp_path):
    client, application = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()
    original_storage = application.upload_advertisement_images.file_storage

    class FailingStorage:
        def __init__(self):
            self.stores = 0

        def store(self, content, extension):
            self.stores += 1
            if self.stores == 2:
                raise OSError("storage unavailable")
            return original_storage.store(content, extension)

        def discard(self, file_path):
            original_storage.discard(file_path)

        def schedule_delete(self, file_path):
            original_storage.schedule_delete(file_path)

        def read(self, file_path):
            return original_storage.read(file_path)

        def commit(self):
            original_storage.commit()

        def rollback(self):
            original_storage.rollback()

    application.upload_advertisement_images.file_storage = FailingStorage()

    response = upload_images(client, created["id"], headers, count=2)

    assert response.status_code == 500
    assert list(tmp_path.iterdir()) == []
    assert application.get_advertisement.execute(UUID(created["id"])).images == ()


def test_repository_failure_cleans_new_upload_files(advertisement_api, tmp_path):
    client, application = advertisement_api
    _, headers = authenticate(client, "owner@example.com", "09123456781", "1234567891")
    created = client.post(
        "/api/v1/advertisements", json=advertisement_payload(), headers=headers
    ).json()

    def fail_update(advertisement):
        raise RuntimeError("database write failed")

    application.upload_advertisement_images.advertisements.update = fail_update
    response = upload_images(client, created["id"], headers)

    assert response.status_code == 500
    assert list(tmp_path.iterdir()) == []
    assert application.get_advertisement.execute(UUID(created["id"])).images == ()
