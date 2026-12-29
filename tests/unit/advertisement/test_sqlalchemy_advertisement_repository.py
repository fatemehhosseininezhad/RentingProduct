from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import SetAdvertisementAvailability
from rental_marketplace.advertisement.application.use_cases.update_advertisement import UpdateAdvertisement
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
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
    repository = SQLAlchemyAdvertisementRepository(session)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7)

    repository.add(advertisement)
    restored = repository.get_by_id(advertisement.id)
    reader_data = SQLAlchemyAdvertisementReader(session).get_by_id(advertisement.id)

    assert restored is not None
    assert restored.daily_price == advertisement.daily_price
    assert restored.status is AdvertisementStatus.ACTIVE
    assert reader_data is not None and reader_data.is_available
    assert [item.id for item in repository.get_active()] == [restored.id]


def test_advertisement_repository_round_trips_and_updates_images(session):
    repository = SQLAlchemyAdvertisementRepository(session)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7)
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
    repository = SQLAlchemyAdvertisementRepository(session)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7)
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
    repository = SQLAlchemyAdvertisementRepository(session)
    advertisement = Advertisement(uuid4(), "Camera", "Lens kit", Money(1200, "IRT"), 7)
    repository.add(advertisement)

    with pytest.raises(ValueError, match="Only the owner"):
        UpdateAdvertisement(repository).execute(
            advertisement.id, uuid4(), "Nope", "Nope", Money(1, "IRT"), 1
        )


def test_repository_filters_active_titles_case_insensitively_and_keeps_newest_first(session):
    repository = SQLAlchemyAdvertisementRepository(session)
    owner_id = uuid4()
    first = Advertisement(owner_id, "Mirrorless Camera", "Lens", Money(100, "IRT"), 3)
    second = Advertisement(owner_id, "Camera tripod", "Tripod", Money(200, "IRT"), 4)
    inactive = Advertisement(owner_id, "Camera bag", "Bag", Money(300, "IRT"), 5)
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
    repository = SQLAlchemyAdvertisementRepository(session)
    owner_id = uuid4()
    active = Advertisement(owner_id, "Camera", "Lens", Money(100, "IRT"), 3)
    inactive = Advertisement(owner_id, "Tripod", "Stand", Money(200, "IRT"), 4)
    other_owner = Advertisement(uuid4(), "Other", "Item", Money(300, "IRT"), 5)
    repository.add(active)
    repository.add(inactive)
    repository.add(other_owner)
    SetAdvertisementAvailability(repository).execute(inactive.id, owner_id, False)

    found = repository.get_by_owner_id(owner_id)

    assert {advertisement.id for advertisement in found} == {active.id, inactive.id}
