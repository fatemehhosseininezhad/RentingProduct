from rental_marketplace.payment.application.dto.gateway_result import GatewayTimeout
from rental_marketplace.refund.application.dto.refund_gateway_result import (
    RefundGatewayResult,
    RefundGatewayStatus,
)


class FakeRefundGateway:
    name = "fake"

    def __init__(self):
        self.outcome = RefundGatewayStatus.SUCCEEDED
        self.timeout = False
        self._results: dict[str, RefundGatewayResult] = {}

    def request_refund(
        self,
        original_authority: str,
        original_transaction_id: str,
        amount: int,
        idempotency_key: str,
    ) -> RefundGatewayResult:
        if self.timeout:
            self._results.setdefault(
                idempotency_key,
                RefundGatewayResult(
                    self.outcome,
                    f"fake-refund-{idempotency_key}",
                    f"fake-ref-{idempotency_key}"
                    if self.outcome is RefundGatewayStatus.SUCCEEDED else None,
                ),
            )
            raise GatewayTimeout("Fake refund outcome is unknown.")
        result = RefundGatewayResult(
            self.outcome,
            f"fake-refund-{idempotency_key}",
            f"fake-ref-{idempotency_key}"
            if self.outcome is RefundGatewayStatus.SUCCEEDED else None,
        )
        self._results[idempotency_key] = result
        return result

    def get_refund_status(
        self, reference: str | None, idempotency_key: str
    ) -> RefundGatewayResult:
        return self._results.get(
            idempotency_key,
            RefundGatewayResult(RefundGatewayStatus.UNKNOWN, reference),
        )
