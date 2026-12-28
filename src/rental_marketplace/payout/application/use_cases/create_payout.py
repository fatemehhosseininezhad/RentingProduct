from uuid import UUID

from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class CreatePayout:
    def __init__(self, payout_repository: PayoutRepository):
        self.payout_repository = payout_repository

    def execute(
        self,
        rental_id: UUID,
        recipient_id: UUID,
        recipient_iban: IBAN,
        amount: Money,
        purpose: PayoutPurpose,
    ) -> Payout:
        existing = self.payout_repository.get_by_rental_and_purpose(
            rental_id, purpose
        )
        if existing is not None:
            return existing

        payout = Payout(rental_id, recipient_id, recipient_iban, amount, purpose)
        return self.payout_repository.add(payout)
