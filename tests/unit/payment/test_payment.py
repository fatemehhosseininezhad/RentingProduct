from uuid import uuid4

import pytest

from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.shared.domain.value_objects.money import Money


def create_payment():
    return Payment(uuid4(), uuid4(), Money(500, "IRT"))


def test_payment_paid_transition():
    payment = create_payment()
    payment.mark_as_paid(" tx-1 ")
    assert payment.status is PaymentStatus.PAID
    assert payment.transaction_id == "tx-1"
    assert payment.paid_at is not None
    with pytest.raises(ValueError, match="Only pending"):
        payment.mark_as_paid("tx-2")


def test_payment_failed_transition_and_validation():
    payment = create_payment()
    payment.mark_as_failed()
    assert payment.status is PaymentStatus.FAILED
    with pytest.raises(ValueError, match="Only pending"):
        payment.mark_as_failed()
    with pytest.raises(ValueError, match="cannot be empty"):
        create_payment().mark_as_paid(" ")
    with pytest.raises(TypeError, match="Rental ID"):
        Payment("bad", uuid4(), Money(1, "IRT"))
