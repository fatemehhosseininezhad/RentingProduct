from uuid import UUID

from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.domain.aggregates.payment import Payment


class GetUserPayments:
    def __init__(self, repository: PaymentRepository):
        self.repository = repository

    def execute(self, payer_id: UUID, limit: int = 50, offset: int = 0) -> list[Payment]:
        if not isinstance(payer_id, UUID):
            raise TypeError("Payer ID must be a UUID.")
        return self.repository.get_by_payer_id(payer_id, limit, offset)
