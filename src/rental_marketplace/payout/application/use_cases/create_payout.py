from uuid import UUID

from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.shared.domain.value_objects.money import Money


class CreatePayout:
    def __init__(self, payout_repository: PayoutRepository):
        self.payout_repository = payout_repository

    def execute(self, rental_id: UUID, owner_id: UUID, amount: Money) -> Payout:
        payout = Payout(rental_id, owner_id, amount)
        self.payout_repository.add(payout)
        return payout
