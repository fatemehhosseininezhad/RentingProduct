from uuid import uuid4

import pytest

from rental_marketplace.payout.application.use_cases.create_payout import CreatePayout
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.shared.domain.value_objects.money import Money


class PayoutRepositoryFake:
    def __init__(self):
        self.added = []

    def add(self, payout):
        self.added.append(payout)


def test_create_payout_persists_aggregate():
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)
    rental_id, owner_id, amount = uuid4(), uuid4(), Money(600, "IRT")

    payout = use_case.execute(rental_id, owner_id, amount)

    assert payout.rental_id == rental_id
    assert payout.owner_id == owner_id
    assert payout.amount == amount
    assert payout.status is PayoutStatus.PENDING
    assert repository.added == [payout]


def test_invalid_payout_is_not_persisted():
    repository = PayoutRepositoryFake()
    use_case = CreatePayout(repository)

    with pytest.raises(TypeError, match="Rental ID"):
        use_case.execute("bad", uuid4(), Money(600, "IRT"))
    assert repository.added == []
