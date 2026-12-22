
from datetime import date, timedelta
from uuid import uuid4

import pytest

from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus

from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.domain.value_objects.address import Address


def create_rental(
    renter_id=None,
    owner_id=None,
):
    return Rental(
        advertisement_id=uuid4(),
        reservation_lock_id=uuid4(),
        renter_id=renter_id or uuid4(),
        owner_id=owner_id or uuid4(),
        period=RentalPeriod(
            start_date=date(2026, 12, 22),
            end_date=date(2026, 12, 25),
        ),
        daily_price=Money(
            amount=200000,
            currency="IRT",
        ),
        pickup_address=Address(
            country="iran",
            city="Tehran",
            street="Valiasr Street",
            postal_code="1234567890",
        ),
        return_address=Address(
            country="iran",
            city="Tehran",
            street="Shariati Street",
            postal_code="1234567891",
        ),
    )


def test_create_rental():
    renter_id = uuid4()
    owner_id = uuid4()

    rental = create_rental(
        renter_id=renter_id,
        owner_id=owner_id,
    )

    assert rental.id is not None
    assert isinstance(rental.reservation_lock_id, type(uuid4()))
    assert rental.renter_id == renter_id
    assert rental.owner_id == owner_id

    assert rental.period.duration_days == 3
    assert rental.daily_price.amount == 200000

    assert rental.total_price.amount == 600000
    assert rental.total_price.currency == "IRT"

    assert rental.status == RentalStatus.PENDING_PAYMENT

    assert rental.pickup_address.city == "Tehran"
    assert rental.return_address.city == "Tehran"

    assert rental.created_at is not None
    assert rental.expires_at > rental.created_at


def test_rental_stores_reservation_lock_id_and_rejects_assignment():
    reservation_lock_id = uuid4()
    rental = Rental(
        advertisement_id=uuid4(),
        reservation_lock_id=reservation_lock_id,
        renter_id=uuid4(),
        owner_id=uuid4(),
        period=RentalPeriod(date(2026, 12, 22), date(2026, 12, 25)),
        daily_price=Money(200000, "IRT"),
        pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
        return_address=Address("Iran", "Tehran", "Return", "1234567891"),
    )

    assert rental.reservation_lock_id == reservation_lock_id
    with pytest.raises(AttributeError):
        rental.reservation_lock_id = uuid4()


def test_rental_rejects_invalid_reservation_lock_id():
    with pytest.raises(TypeError, match="Reservation lock ID must be a UUID"):
        Rental(
            advertisement_id=uuid4(),
            reservation_lock_id="not-a-uuid",
            renter_id=uuid4(),
            owner_id=uuid4(),
            period=RentalPeriod(date(2026, 12, 22), date(2026, 12, 25)),
            daily_price=Money(200000, "IRT"),
            pickup_address=Address("Iran", "Tehran", "Pickup", "1234567890"),
            return_address=Address("Iran", "Tehran", "Return", "1234567891"),
        )


def test_renter_cannot_rent_own_advertisement():
    user_id = uuid4()

    with pytest.raises(
        ValueError,
        match="Renter and owner cannot be the same user.",
    ):
        create_rental(
            renter_id=user_id,
            owner_id=user_id,
        )


def test_confirm_payment():
    rental = create_rental()

    rental.confirm_payment()

    assert rental.status == RentalStatus.CONFIRMED


def test_rental_cannot_expire_before_payment_deadline():
    rental = create_rental()

    now = rental.expires_at - timedelta(seconds=1)

    with pytest.raises(
        ValueError,
        match="Payment hold has not expired yet.",
    ):
        rental.expire(now=now)

    assert rental.status == RentalStatus.PENDING_PAYMENT


def test_rental_expires_after_payment_deadline():
    rental = create_rental()

    rental.expire(now=rental.expires_at)

    assert rental.status == RentalStatus.EXPIRED


def test_rental_full_lifecycle():
    rental = create_rental()
    with pytest.raises(ValueError, match="not confirmed"):
        rental.confirm_receipt()

    rental.confirm_payment(now=rental.created_at)
    rental.confirm_receipt()
    assert rental.status == RentalStatus.ACTIVE
    assert rental.picked_up_at is not None

    rental.request_return()
    assert rental.status == RentalStatus.RETURN_PENDING
    assert rental.return_requested_at is not None
    rental.confirm_return()
    assert rental.status == RentalStatus.COMPLETED
    assert rental.returned_at is not None


def test_rental_rejects_repeated_or_out_of_order_transitions():
    rental = create_rental()
    with pytest.raises(ValueError, match="not active"):
        rental.request_return()
    with pytest.raises(ValueError, match="not pending"):
        rental.confirm_return()

    rental.confirm_payment(now=rental.created_at)
    with pytest.raises(ValueError, match="not waiting for payment"):
        rental.confirm_payment(now=rental.created_at)

    expired = create_rental()
    with pytest.raises(ValueError, match="hold has expired"):
        expired.confirm_payment(now=expired.expires_at)
