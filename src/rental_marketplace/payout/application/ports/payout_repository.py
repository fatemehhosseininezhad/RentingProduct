from uuid import UUID
from typing import Protocol

from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose


class PayoutRepository(Protocol):
    def add(self, payout: Payout) -> Payout:
        ...

    def get_by_id(self, payout_id: UUID) -> Payout | None:
        ...

    def get_by_recipient_id(
        self, recipient_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Payout]:
        ...

    def get_by_rental_and_purpose(
        self,
        rental_id: UUID,
        purpose: PayoutPurpose,
    ) -> Payout | None:
        ...

    def update(self, payout: Payout) -> None:
        ...

    def claim_for_processing(self, payout_id: UUID) -> Payout | None:
        ...

    def get_unknown(self, limit: int = 100) -> list[Payout]:
        ...

    def commit(self) -> None:
        ...
