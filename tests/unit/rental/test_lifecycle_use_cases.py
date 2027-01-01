from datetime import date
from uuid import uuid4

import pytest

from rental_marketplace.rental.application.use_cases.confirm_receipt import ConfirmReceipt
from rental_marketplace.rental.application.use_cases.confirm_return import ConfirmReturn
from rental_marketplace.rental.application.use_cases.expire_rental import ExpireRental
from rental_marketplace.rental.application.use_cases.mark_delivery_failed import MarkDeliveryFailed
from rental_marketplace.rental.application.use_cases.request_return import RequestReturn
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_receipt_confirmed import RentalReceiptConfirmed
from rental_marketplace.shared.integration_events.rental_completed import RentalCompleted


class RentalRepositoryFake:
    def __init__(self, rental):
        self.rental = rental
        self.updated = []
        self.overlapping = []

    def get_by_id(self, rental_id):
        return self.rental if rental_id == self.rental.id else None

    def update(self, rental):
        self.updated.append(rental)

    def find_confirmed_overlapping(self, advertisement_id, start_date, end_date, exclude_rental_id):
        return self.overlapping


class EventPublisherFake:
    def __init__(self):
        self.events = []

    def publish(self, event):
        self.events.append(event)


def make_rental():
    return Rental(
        uuid4(), uuid4(), uuid4(), uuid4(),
        RentalPeriod(date(2027, 1, 1), date(2027, 1, 4)),
        Money(300, "IRT"),
        Address("Iran", "Tehran", "Pickup", "123"),
        Address("Iran", "Tehran", "Return", "456"),
    )


def test_confirm_receipt_authorizes_renter_and_publishes_settlement_data():
    rental = make_rental()
    rental.confirm_payment(now=rental.created_at)
    repository = RentalRepositoryFake(rental)
    publisher = EventPublisherFake()

    result = ConfirmReceipt(repository, publisher).execute(rental.id, rental.renter_id)

    assert result.status is RentalStatus.ACTIVE
    assert repository.updated == [rental]
    assert publisher.events == [RentalReceiptConfirmed(rental.id, rental.owner_id, rental.total_price)]

    with pytest.raises(ValueError, match="Only the renter"):
        ConfirmReceipt(repository, publisher).execute(rental.id, uuid4())


def test_delivery_failure_authorizes_renter_and_publishes_refund_data():
    rental = make_rental()
    rental.confirm_payment(now=rental.created_at)
    repository = RentalRepositoryFake(rental)
    publisher = EventPublisherFake()

    result = MarkDeliveryFailed(repository, publisher).execute(rental.id, rental.renter_id)

    assert result.status is RentalStatus.DELIVERY_FAILED
    assert publisher.events == [RentalDeliveryFailed(rental.id, rental.renter_id, rental.total_price)]
    with pytest.raises(ValueError, match="Only the renter"):
        MarkDeliveryFailed(repository, publisher).execute(rental.id, uuid4())


def test_return_use_cases_enforce_roles_and_persist():
    rental = make_rental()
    rental.confirm_payment(now=rental.created_at)
    rental.confirm_receipt(rental.created_at)
    repository = RentalRepositoryFake(rental)

    with pytest.raises(ValueError, match="Only the renter"):
        RequestReturn(repository).execute(rental.id, uuid4())
    RequestReturn(repository).execute(rental.id, rental.renter_id)
    publisher = EventPublisherFake()
    with pytest.raises(ValueError, match="Only the owner"):
        ConfirmReturn(repository, publisher).execute(rental.id, uuid4())
    ConfirmReturn(repository, publisher).execute(rental.id, rental.owner_id)

    assert rental.status is RentalStatus.COMPLETED
    assert len(repository.updated) == 2


def test_late_return_marks_overlapping_future_rental_failed_and_publishes_refund():
    from datetime import datetime, timezone

    late_rental = make_rental()
    late_rental.confirm_payment(now=late_rental.created_at)
    late_rental.confirm_receipt(late_rental.created_at)
    late_rental.request_return(late_rental.created_at)

    affected = Rental(
        uuid4(), late_rental.advertisement_id, uuid4(), late_rental.owner_id,
        RentalPeriod(date(2027, 1, 3), date(2027, 1, 6)),
        Money(300, "IRT"),
        Address("Iran", "Tehran", "Pickup", "123"),
        Address("Iran", "Tehran", "Return", "456"),
    )
    affected.confirm_payment(now=affected.created_at)
    repository = RentalRepositoryFake(late_rental)
    repository.overlapping = [affected]
    publisher = EventPublisherFake()
    now = datetime(2027, 1, 5, tzinfo=timezone.utc)

    ConfirmReturn(repository, publisher).execute(late_rental.id, late_rental.owner_id, now)

    assert affected.status is RentalStatus.DELIVERY_FAILED
    assert publisher.events == [
        RentalCompleted(late_rental.id, late_rental.owner_id, late_rental.total_price),
        RentalDeliveryFailed(affected.id, affected.renter_id, affected.total_price),
    ]


def test_expire_rental_loads_and_persists():
    rental = make_rental()
    repository = RentalRepositoryFake(rental)

    result = ExpireRental(repository).execute(rental.id, rental.expires_at)

    assert result.status is RentalStatus.EXPIRED
    assert repository.updated == [rental]
