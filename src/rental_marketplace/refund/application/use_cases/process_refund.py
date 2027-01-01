from uuid import UUID

from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.refund.domain.enums.refund_status import RefundStatus
from rental_marketplace.refund.application.dto.refund_gateway_result import RefundGatewayStatus
from rental_marketplace.refund.application.ports.refund_gateway import RefundGateway
from rental_marketplace.refund.application.ports.refund_repository import RefundRepository
from rental_marketplace.refund.domain.aggregates.refund import Refund
from rental_marketplace.payment.application.dto.gateway_result import GatewayTimeout


class ProcessRefund:
    def __init__(
        self,
        refunds: RefundRepository,
        payments: PaymentRepository,
        gateway: RefundGateway,
    ):
        self.refunds = refunds
        self.payments = payments
        self.gateway = gateway

    def execute(self, refund_id: UUID) -> Refund:
        refund = self.refunds.get_by_id(refund_id)
        if refund is None:
            raise LookupError("Refund not found.")
        if refund.status is not RefundStatus.PENDING:
            return refund
        payment = self.payments.get_by_id(refund.payment_id)
        if payment is None or payment.gateway_authority is None or payment.transaction_id is None:
            refund.mark_unknown()
            self.refunds.update(refund)
            self.refunds.commit()
            return refund

        refund.start_processing()
        self.refunds.update(refund)
        self.refunds.commit()
        try:
            result = self.gateway.request_refund(
                payment.gateway_authority,
                payment.transaction_id,
                refund.amount.amount,
                refund.idempotency_key,
            )
        except GatewayTimeout:
            refund.mark_unknown()
        else:
            refund.set_gateway_reference(result.reference)
            if result.status is RefundGatewayStatus.SUCCEEDED and result.transaction_id:
                refund.mark_succeeded(result.transaction_id)
            elif result.status is RefundGatewayStatus.FAILED:
                refund.mark_failed()
            else:
                refund.mark_unknown()
        self.refunds.update(refund)
        self.refunds.commit()
        return refund
