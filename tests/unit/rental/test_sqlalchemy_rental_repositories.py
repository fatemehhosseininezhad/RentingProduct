from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.payment.infrastructure.readers.sqlalchemy_rental_reader import SQLAlchemyRentalReader
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.entities.reservation_lock import ReservationLock
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.rental.infrastructure.repositories.sqlalchemy_rental_repository import SQLAlchemyRentalRepository
from rental_marketplace.rental.infrastructure.repositories.sqlalchemy_reservation_lock_repository import SQLAlchemyReservationLockRepository
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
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


def make_rental(now=None):
    return Rental(
        advertisement_id=uuid4(),
        reservation_lock_id=uuid4(),
        renter_id=uuid4(),
        owner_id=uuid4(),
        period=RentalPeriod(date(2027, 1, 1), date(2027, 1, 4)),
        daily_price=Money(200_000, "IRT"),
        pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
        return_address=Address("Iran", "Tehran", "Return", "1234567891"),
        now=now,
    )


def test_rental_repository_reconstructs_lifecycle_state_and_reader(session):
    rental = make_rental()
    payment_id = uuid4()
    rental.confirm_payment(rental.created_at, payment_id)
    rental.confirm_receipt(rental.created_at + timedelta(minutes=1))
    rental.request_return(rental.created_at + timedelta(minutes=2))
    rental.confirm_return(rental.created_at + timedelta(minutes=3))
    repository = SQLAlchemyRentalRepository(session)

    repository.add(rental)
    restored = repository.get_by_id(rental.id)
    reader_data = SQLAlchemyRentalReader(session).get_by_id(rental.id)

    assert restored is not None
    assert restored.payment_id == payment_id
    assert restored.status is RentalStatus.COMPLETED
    assert restored.period == rental.period
    assert restored.daily_price == rental.daily_price
    assert restored.total_price == rental.total_price
    assert restored.picked_up_at == rental.picked_up_at
    assert restored.return_requested_at == rental.return_requested_at
    assert restored.returned_at == rental.returned_at
    assert reader_data is not None
    assert reader_data.renter_id == rental.renter_id
    assert reader_data.total_price == rental.total_price
    assert not reader_data.is_payable


def test_repository_finds_confirmed_rentals_blocked_by_late_return(session):
    advertisement_id = uuid4()
    current = make_rental()
    affected = Rental(
        advertisement_id=advertisement_id,
        reservation_lock_id=uuid4(),
        renter_id=uuid4(),
        owner_id=uuid4(),
        period=RentalPeriod(date(2027, 1, 3), date(2027, 1, 6)),
        daily_price=Money(200_000, "IRT"),
        pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
        return_address=Address("Iran", "Tehran", "Return", "1234567891"),
    )
    unaffected = Rental(
        advertisement_id=advertisement_id,
        reservation_lock_id=uuid4(),
        renter_id=uuid4(),
        owner_id=uuid4(),
        period=RentalPeriod(date(2027, 1, 5), date(2027, 1, 7)),
        daily_price=Money(200_000, "IRT"),
        pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
        return_address=Address("Iran", "Tehran", "Return", "1234567891"),
    )
    current.confirm_payment(current.created_at)
    affected.confirm_payment(affected.created_at)
    unaffected.confirm_payment(unaffected.created_at)
    repository = SQLAlchemyRentalRepository(session)
    repository.add(current)
    repository.add(affected)
    repository.add(unaffected)

    blocked = repository.find_confirmed_overlapping(
        advertisement_id, date(2027, 1, 4), date(2027, 1, 5), current.id
    )

    assert [rental.id for rental in blocked] == [affected.id]


def test_expired_payment_hold_does_not_block_period_or_other_period(session):
    advertisement_id = uuid4()
    first = ReservationLock(
        advertisement_id,
        uuid4(),
        RentalPeriod(date(2027, 1, 1), date(2027, 1, 4)),
        now=datetime.now(timezone.utc) - timedelta(minutes=11),
    )
    repository = SQLAlchemyReservationLockRepository(session)

    assert repository.try_acquire(first)
    session.commit()

    overlapping = ReservationLock(
        advertisement_id,
        uuid4(),
        RentalPeriod(date(2027, 1, 2), date(2027, 1, 3)),
    )
    non_overlapping = ReservationLock(
        advertisement_id,
        uuid4(),
        RentalPeriod(date(2027, 1, 4), date(2027, 1, 6)),
    )

    assert repository.try_acquire(overlapping)
    session.commit()
    assert repository.try_acquire(non_overlapping)


def test_reservation_lock_concurrency_serializes_overlaps_and_allows_disjoint(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'locks.db'}", connect_args={"timeout": 30})
    configure_sqlite_transactions(engine)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    advertisement_id = uuid4()

    def acquire(period):
        with factory() as session:
            acquired = SQLAlchemyReservationLockRepository(session).try_acquire(
                ReservationLock(advertisement_id, uuid4(), period)
            )
            session.commit()
            return acquired

    barrier = Barrier(2)

    def synchronized_acquire(period):
        barrier.wait()
        return acquire(period)

    with ThreadPoolExecutor(max_workers=2) as pool:
        overlap_results = list(pool.map(
            synchronized_acquire,
            [RentalPeriod(date(2027, 2, 1), date(2027, 2, 4))] * 2,
        ))

    assert sorted(overlap_results) == [False, True]
    first_disjoint = acquire(RentalPeriod(date(2027, 3, 1), date(2027, 3, 4)))
    second_disjoint = acquire(RentalPeriod(date(2027, 3, 4), date(2027, 3, 6)))
    assert first_disjoint and second_disjoint
    engine.dispose()
