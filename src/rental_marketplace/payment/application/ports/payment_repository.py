from typing import Protocol
from uuid import UUID

from rental_marketplace.payment.domain.aggregates.payment import Payment


class PaymentRepository(Protocol):

    def add(self, payment: Payment) -> None:
        ...

    def update(self, payment: Payment) -> None:
        ...

    def get_by_id(self, payment_id: UUID) -> Payment | None:
        ...

    def get_by_rental_id(self, rental_id: UUID) -> Payment | None:
        ...