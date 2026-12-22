from uuid import uuid4

import pytest

from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.shared.domain.value_objects.money import Money


def create_payout():
    return Payout(uuid4(), uuid4(), Money(500, "IRT"))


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
