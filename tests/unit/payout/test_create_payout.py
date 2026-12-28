from uuid import uuid4

import pytest

from rental_marketplace.payout.application.use_cases.create_payout import CreatePayout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class PayoutRepositoryFake:
    def __init__(self):
        self.added = []

    def add(self, payout):
        self.added.append(payout)
        return payout

    def get_by_rental_and_purpose(self, rental_id, purpose):
        return next(
            (
                payout
                for payout in self.added
                if payout.rental_id == rental_id and payout.purpose is purpose
            ),
            None,
        )


@pytest.mark.parametrize(
    "purpose",
    [PayoutPurpose.OWNER_SETTLEMENT, PayoutPurpose.RENTER_REFUND],
)
def test_create_payout_persists_aggregate(purpose):
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)
    rental_id, recipient_id = uuid4(), uuid4()
    recipient_iban = IBAN("IR840629600000001003242000")
    amount = Money(600, "IRT")

    payout = use_case.execute(rental_id, recipient_id, recipient_iban, amount, purpose)

    assert payout.rental_id == rental_id
    assert payout.recipient_id == recipient_id
    assert payout.recipient_iban == recipient_iban
    assert payout.purpose is purpose
    assert payout.amount == amount
    assert payout.status is PayoutStatus.PENDING
    assert repository.added == [payout]


def test_invalid_payout_is_not_persisted():
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)

    with pytest.raises(TypeError, match="Rental ID"):
        use_case.execute(
            "bad",
            uuid4(),
            IBAN("IR840629600000001003242000"),
            Money(600, "IRT"),
            PayoutPurpose.OWNER_SETTLEMENT,
        )
    assert repository.added == []


def test_create_payout_does_not_persist_invalid_purpose():
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)

    with pytest.raises(TypeError, match="Payout purpose"):
        use_case.execute(
            uuid4(),
            uuid4(),
            IBAN("IR840629600000001003242000"),
            Money(600, "IRT"),
            "refund",
        )

    assert repository.added == []


def test_create_payout_is_idempotent_per_rental_and_purpose():
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)
    args = (
        uuid4(), uuid4(), IBAN("IR840629600000001003242000"),
        Money(600, "IRT"), PayoutPurpose.RENTER_REFUND,
    )
    first = use_case.execute(*args)
    duplicate = use_case.execute(*args)

    assert duplicate is first
    assert repository.added == [first]
