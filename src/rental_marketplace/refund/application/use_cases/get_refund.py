from uuid import UUID

from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.refund.application.ports.refund_repository import RefundRepository
from rental_marketplace.refund.domain.aggregates.refund import Refund


class GetRefund:
    def __init__(self, repository: RefundRepository, payments: PaymentRepository):
        self.repository = repository
        self.payments = payments

    def execute(self, refund_id: UUID, user_id: UUID) -> Refund:
        refund = self.repository.get_by_id(refund_id)
        if refund is None:
            raise LookupError("Refund not found.")
        payment = self.payments.get_by_id(refund.payment_id)
        if payment is None:
            raise LookupError("Refund not found.")
        if payment.payer_id != user_id:
            raise PermissionError("Refund access is not allowed.")
        return refund
