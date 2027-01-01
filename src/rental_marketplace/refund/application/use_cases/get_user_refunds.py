from uuid import UUID

from rental_marketplace.refund.application.ports.refund_repository import RefundRepository
from rental_marketplace.refund.domain.aggregates.refund import Refund


class GetUserRefunds:
    def __init__(self, repository: RefundRepository):
        self.repository = repository

    def execute(self, payer_id: UUID, limit: int = 50, offset: int = 0) -> list[Refund]:
        return self.repository.get_by_payer_id(payer_id, limit, offset)
