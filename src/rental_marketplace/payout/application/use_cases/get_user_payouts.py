from uuid import UUID

from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout


class GetUserPayouts:
    def __init__(self, repository: PayoutRepository):
        self.repository = repository

    def execute(self, recipient_id: UUID, limit: int = 50, offset: int = 0) -> list[Payout]:
        if not isinstance(recipient_id, UUID):
            raise TypeError("Recipient ID must be a UUID.")
        return self.repository.get_by_recipient_id(recipient_id, limit, offset)
