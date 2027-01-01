from rental_marketplace.refund.application.dto.refund_gateway_result import RefundGatewayStatus
from rental_marketplace.refund.application.ports.refund_gateway import RefundGateway
from rental_marketplace.refund.application.ports.refund_repository import RefundRepository


class ReconcileRefunds:
    def __init__(self, repository: RefundRepository, gateway: RefundGateway):
        self.repository = repository
        self.gateway = gateway

    def execute(self, limit: int = 100) -> int:
        reconciled = 0
        refunds = self.repository.get_unknown(limit)
        self.repository.commit()
        for refund in refunds:
            result = self.gateway.get_refund_status(
                refund.gateway_reference, refund.idempotency_key
            )
            if result.status is RefundGatewayStatus.SUCCEEDED and result.transaction_id:
                refund.mark_succeeded(result.transaction_id)
            elif result.status is RefundGatewayStatus.FAILED:
                refund.mark_failed()
            else:
                continue
            self.repository.update(refund)
            reconciled += 1
        self.repository.commit()
        return reconciled
