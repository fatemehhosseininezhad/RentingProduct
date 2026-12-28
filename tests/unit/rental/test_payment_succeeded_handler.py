from datetime import date, timedelta
from uuid import uuid4

import pytest

from rental_marketplace.rental.application.event_handlers.payment_succeeded_handler import (
    PaymentSucceededHandler,
)
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded
from rental_marketplace.shared.integration_events.rental_payment_rejected import (
    RentalPaymentRejected,
)


class RentalRepositoryFake:
    def __init__(self, rental):
        self.rental = rental
        self.updated = []

    def get_by_id(self, rental_id):
        return self.rental if self.rental.id == rental_id else None

    def update(self, rental):
        self.updated.append(rental)


class EventPublisherFake:
    def __init__(self):
        self.published = []

    def publish(self, event):
        self.published.append(event)


def make_rental():
    return Rental(
        advertisement_id=uuid4(),
        reservation_lock_id=uuid4(),
        renter_id=uuid4(),
        owner_id=uuid4(),
        period=RentalPeriod(date(2026, 12, 22), date(2026, 12, 25)),
        daily_price=Money(200_000, "IRT"),
        pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
        return_address=Address("Iran", "Tehran", "Return", "1234567891"),
    )


def setup(rental):
    repository = RentalRepositoryFake(rental)
    publisher = EventPublisherFake()
    return PaymentSucceededHandler(repository, publisher), repository, publisher


def payment_succeeded(rental, payer_id=None):
    return PaymentSucceeded(
        payment_id=uuid4(),
        rental_id=rental.id,
        payer_id=payer_id or rental.renter_id,
        amount=rental.total_price,
    )


def test_payment_before_expiration_confirms_rental():
    rental = make_rental()
    handler, repository, publisher = setup(rental)

    handler.handle(payment_succeeded(rental), now=rental.created_at + timedelta(minutes=5))

    assert rental.status is RentalStatus.CONFIRMED
    assert repository.updated == [rental]
    assert publisher.published == []


def test_payment_after_expiration_expires_rental_and_publishes_rejection():
    rental = make_rental()
    handler, repository, publisher = setup(rental)
    payment = payment_succeeded(rental)

    handler.handle(payment, now=rental.expires_at)

    assert rental.status is RentalStatus.EXPIRED
    assert repository.updated == [rental]
    assert publisher.published == [
        RentalPaymentRejected(
            payment_id=payment.payment_id,
            rental_id=rental.id,
            renter_id=rental.renter_id,
            amount=rental.total_price,
        )
    ]


def test_payment_from_non_renter_is_rejected():
    rental = make_rental()
    handler, repository, publisher = setup(rental)

    with pytest.raises(ValueError, match="payer does not match"):
        handler.handle(payment_succeeded(rental, uuid4()))

    assert rental.status is RentalStatus.PENDING_PAYMENT
    assert repository.updated == []
    assert publisher.published == []


def test_payment_for_non_pending_rental_keeps_invalid_state_error():
    rental = make_rental()
    rental.confirm_payment(now=rental.created_at)
    handler, repository, publisher = setup(rental)

    with pytest.raises(ValueError, match="not waiting for payment"):
        handler.handle(payment_succeeded(rental), now=rental.expires_at)

    assert rental.status is RentalStatus.CONFIRMED
    assert repository.updated == []
    assert publisher.published == []


def test_duplicate_late_payment_event_does_not_publish_twice():
    rental = make_rental()
    handler, repository, publisher = setup(rental)
    payment = payment_succeeded(rental)

    handler.handle(payment, now=rental.expires_at)
    handler.handle(payment, now=rental.expires_at)

    assert rental.status is RentalStatus.EXPIRED
    assert len(repository.updated) == 1
    assert len(publisher.published) == 1
