from typing import Protocol

from rental_marketplace.refund.application.dto.refund_gateway_result import RefundGatewayResult


class RefundGateway(Protocol):
    def request_refund(
        self,
        original_authority: str,
        original_transaction_id: str,
        amount: int,
        idempotency_key: str,
    ) -> RefundGatewayResult: ...

    def get_refund_status(
        self, reference: str | None, idempotency_key: str
    ) -> RefundGatewayResult: ...
