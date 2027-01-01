from uuid import UUID

from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.refund.application.ports.refund_repository import RefundRepository
from rental_marketplace.refund.domain.aggregates.refund import Refund


class CreateRefund:
    def __init__(self, payments: PaymentRepository, refunds: RefundRepository):
        self.payments = payments
        self.refunds = refunds

    def execute(self, payment_id: UUID, idempotency_key: str) -> Refund:
        if not isinstance(payment_id, UUID):
            raise TypeError("Payment ID must be a UUID.")
        existing = self.refunds.get_by_payment_id(payment_id)
        if existing is not None:
            return existing
        payment = self.payments.get_by_id(payment_id)
        if payment is None or payment.status is not PaymentStatus.SUCCEEDED:
            raise ValueError("Refund requires a successful payment.")
        refund = Refund(payment.id, payment.amount, idempotency_key)
        return self.refunds.add(refund)
