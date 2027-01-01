from typing import Protocol
from uuid import UUID

from rental_marketplace.payment.domain.aggregates.payment import Payment


class PaymentRepository(Protocol):

    def add(self, payment: Payment) -> None:
        ...

    def update(self, payment: Payment) -> None:
        ...

    def update_if_status(self, payment: Payment, statuses: tuple) -> bool:
        ...

    def get_by_id(self, payment_id: UUID) -> Payment | None:
        ...

    def get_by_rental_id(self, rental_id: UUID) -> Payment | None:
        ...

    def get_by_payer_id(
        self, payer_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Payment]:
        ...

    def get_by_gateway_authority(self, authority: str) -> Payment | None:
        ...

    def get_unknown(self, limit: int = 100) -> list[Payment]:
        ...

    def commit(self) -> None:
        ...
