from uuid import uuid4
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import SetAdvertisementAvailability
from rental_marketplace.advertisement.application.use_cases.update_advertisement import UpdateAdvertisement
from rental_marketplace.composition_root import build_application
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.advertisement.infrastructure.repositories.sqlalchemy_advertisement_repository import SQLAlchemyAdvertisementRepository
from rental_marketplace.rental.infrastructure.readers.sqlalchemy_advertisement_reader import SQLAlchemyAdvertisementReader
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database import configure_sqlite_transactions


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    configure_sqlite_transactions(engine)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as db_session:
        yield db_session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_advertisement_repository_round_trip_and_reader(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7, policy)

    repository.add(advertisement)
    restored = repository.get_by_id(advertisement.id)
    reader_data = SQLAlchemyAdvertisementReader(session).get_by_id(advertisement.id)

    assert restored is not None
    assert restored.daily_price == advertisement.daily_price
    assert restored.status is AdvertisementStatus.ACTIVE
    assert reader_data is not None and reader_data.is_available
    assert [item.id for item in repository.get_active()] == [restored.id]


def test_advertisement_repository_round_trips_and_updates_images(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7, policy)
    first = advertisement.add_image("first.png")
    second = advertisement.add_image("second.webp")
    repository.add(advertisement)

    restored = repository.get_by_id(advertisement.id)
    assert restored is not None
    assert [(image.id, image.storage_key, image.position) for image in restored.images] == [
        (first.id, "first.png", 0),
        (second.id, "second.webp", 1),
    ]

    restored.remove_image(first.id)
    restored.add_image("third.jpg")
    repository.update(restored)
    updated = repository.get_by_id(advertisement.id)

    assert updated is not None
    assert [(image.storage_key, image.position) for image in updated.images] == [
        ("second.webp", 0),
        ("third.jpg", 1),
    ]


def test_advertisement_owner_can_update_and_toggle_availability(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7, policy)
    repository.add(advertisement)

    updated = UpdateAdvertisement(repository).execute(
        advertisement.id, advertisement.owner_id, "Camera Pro", "Updated", Money(1500, "IRT"), 5
    )
    unavailable = SetAdvertisementAvailability(repository).execute(
        advertisement.id, advertisement.owner_id, False
    )

    assert updated.title == "Camera Pro"
    assert updated.daily_price == Money(1500, "IRT")
    assert unavailable.status is AdvertisementStatus.UNAVAILABLE
    assert repository.get_active() == []


def test_non_owner_cannot_update_advertisement(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7, policy)
    repository.add(advertisement)

    with pytest.raises(ValueError, match="Only the owner"):
        UpdateAdvertisement(repository).execute(
            advertisement.id, uuid4(), "Nope", "Nope", Money(1, "IRT"), 1
        )


def test_repository_filters_active_titles_case_insensitively_and_keeps_newest_first(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    owner_id = uuid4()
    first = Advertisement(owner_id, "Mirrorless Camera", "Lens", Money(100, "IRT"), 3, policy)
    second = Advertisement(owner_id, "Camera tripod", "Tripod", Money(200, "IRT"), 4, policy)
    inactive = Advertisement(owner_id, "Camera bag", "Bag", Money(300, "IRT"), 5, policy)
    repository.add(first)
    repository.add(second)
    repository.add(inactive)
    SetAdvertisementAvailability(repository).execute(inactive.id, owner_id, False)

    found = repository.get_active("cAmErA")

    assert [advertisement.id for advertisement in found] == [second.id, first.id]
    assert {advertisement.id for advertisement in repository.get_active("")} == {
        first.id, second.id
    }


def test_repository_lists_all_owner_advertisements_including_inactive(session):
    policy = AdvertisementPolicy(5)
    repository = SQLAlchemyAdvertisementRepository(session, policy)
    owner_id = uuid4()
    active = Advertisement(owner_id, "Camera", "Lens", Money(100, "IRT"), 3, policy)
    inactive = Advertisement(owner_id, "Tripod", "Stand", Money(200, "IRT"), 4, policy)
    other_owner = Advertisement(uuid4(), "Other", "Item", Money(300, "IRT"), 5, policy)
    repository.add(active)
    repository.add(inactive)
    repository.add(other_owner)
    SetAdvertisementAvailability(repository).execute(inactive.id, owner_id, False)

    found = repository.get_by_owner_id(owner_id)

    assert {advertisement.id for advertisement in found} == {active.id, inactive.id}


def test_repository_rejects_persisted_image_count_above_injected_policy(session):
    storage_policy = AdvertisementPolicy(3)
    writer = SQLAlchemyAdvertisementRepository(session, storage_policy)
    advertisement = Advertisement(
        uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7, storage_policy
    )
    for index in range(storage_policy.max_images):
        advertisement.add_image(f"{index}.png")
    writer.add(advertisement)

    reader = SQLAlchemyAdvertisementRepository(session, AdvertisementPolicy(2))

    with pytest.raises(ValueError, match="at most 2"):
        reader.get_by_id(advertisement.id)


def test_composition_injects_one_settings_policy_for_creation_and_reconstitution(
    session, monkeypatch
):
    monkeypatch.setattr(
        "rental_marketplace.composition_root.get_settings",
        lambda: SimpleNamespace(advertisement_max_images=2),
    )
    application = build_application(session)
    creation_policy = application.create_advertisement.policy
    repository_policy = application.create_advertisement.advertisement_repository.policy

    assert creation_policy is repository_policy
    advertisement = application.create_advertisement.execute(
        uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7
    )
    advertisement.add_image("one.png")
    advertisement.add_image("two.png")
    application.create_advertisement.advertisement_repository.update(advertisement)
    restored = application.get_advertisement.execute(advertisement.id)

    with pytest.raises(ValueError, match="at most 2"):
        restored.ensure_image_capacity(1)
