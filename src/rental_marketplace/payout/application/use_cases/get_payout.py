from uuid import UUID

from rental_marketplace.payout.application.exceptions import (
    PayoutNotFound,
    PayoutOwnershipRequired,
)
from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout


class GetPayout:
    def __init__(self, repository: PayoutRepository):
        self.repository = repository

    def execute(self, payout_id: UUID, user_id: UUID) -> Payout:
        payout = self.repository.get_by_id(payout_id)
        if payout is None:
            raise PayoutNotFound("Payout not found.")
        if payout.recipient_id != user_id:
            raise PayoutOwnershipRequired("Payout access is not allowed.")
        return payout
