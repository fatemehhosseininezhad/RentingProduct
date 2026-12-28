from uuid import uuid4

import pytest

from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


def create_payout(purpose=PayoutPurpose.OWNER_SETTLEMENT):
    return Payout(
        uuid4(),
        uuid4(),
        IBAN("IR840629600000001003242000"),
        Money(500, "IRT"),
        purpose,
    )


@pytest.mark.parametrize(
    "purpose",
    [PayoutPurpose.OWNER_SETTLEMENT, PayoutPurpose.RENTER_REFUND],
)
def test_payout_supports_both_purposes(purpose):
    recipient_id = uuid4()
    recipient_iban = IBAN("IR840629600000001003242000")
    payout = Payout(
        uuid4(), recipient_id, recipient_iban, Money(500, "IRT"), purpose
    )

    assert payout.recipient_id == recipient_id
    assert payout.recipient_iban is recipient_iban
    assert payout.purpose is purpose


def test_payout_validates_recipient_and_payout_details():
    rental_id = uuid4()
    recipient_id = uuid4()
    iban = IBAN("IR840629600000001003242000")
    amount = Money(500, "IRT")
    purpose = PayoutPurpose.OWNER_SETTLEMENT

    with pytest.raises(TypeError, match="Recipient ID"):
        Payout(rental_id, "bad", iban, amount, purpose)
    with pytest.raises(TypeError, match="Recipient IBAN"):
        Payout(rental_id, recipient_id, "bad", amount, purpose)
    with pytest.raises(TypeError, match="Amount"):
        Payout(rental_id, recipient_id, iban, 500, purpose)
    with pytest.raises(TypeError, match="Payout purpose"):
        Payout(rental_id, recipient_id, iban, amount, "owner_settlement")


def test_payout_keeps_iban_snapshot():
    original_iban = IBAN("IR840629600000001003242000")
    payout = Payout(
        uuid4(), uuid4(), original_iban, Money(500, "IRT"),
        PayoutPurpose.OWNER_SETTLEMENT,
    )

    original_iban = IBAN("IR490000000000000000000000")

    assert payout.recipient_iban.value == "IR840629600000001003242000"


def test_payout_processing_completion_and_retry():
    payout = create_payout()
    payout.start_processing()
    assert payout.status is PayoutStatus.PROCESSING and payout.attempt_count == 1
    payout.mark_as_failed()
    payout.start_processing()
    payout.mark_as_completed(" payout-1 ")
    assert payout.status is PayoutStatus.COMPLETED
    assert payout.attempt_count == 2 and payout.transaction_id == "payout-1"
    assert payout.completed_at is not None


def test_payout_rejects_invalid_transitions_and_transaction():
    payout = create_payout()
    with pytest.raises(ValueError, match="Only processing"):
        payout.mark_as_failed()
    payout.start_processing()
    with pytest.raises(ValueError, match="cannot be empty"):
        payout.mark_as_completed(" ")
    payout.mark_as_completed("tx")
    with pytest.raises(ValueError, match="current state"):
        payout.start_processing()
