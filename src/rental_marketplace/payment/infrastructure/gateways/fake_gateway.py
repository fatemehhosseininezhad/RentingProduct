from threading import Lock

from rental_marketplace.payment.application.dto.gateway_result import (
    GatewayResultStatus,
    GatewayTimeout,
    PaymentRequestResult,
    PaymentRequestStatus,
    PaymentVerificationResult,
)


class FakeGateway:
    name = "fake"

    def __init__(self):
        self.request_status = PaymentRequestStatus.ACCEPTED
        self.request_timeout = False
        self.verification_timeout = False
        self._results: dict[str, PaymentVerificationResult] = {}
        self._requests: dict[str, PaymentRequestResult] = {}
        self._lock = Lock()

    def request_payment(
        self,
        payment_id: str,
        amount: int,
        currency: str,
        idempotency_key: str,
        callback_url: str,
    ) -> PaymentRequestResult:
        with self._lock:
            existing = self._requests.get(idempotency_key)
            if existing is not None:
                return existing
            if self.request_timeout:
                authority = f"fake-{payment_id}"
                self._requests[idempotency_key] = PaymentRequestResult(
                    PaymentRequestStatus.ACCEPTED,
                    authority,
                    f"http://fake-gateway.local/pay/{authority}",
                )
                raise GatewayTimeout("Fake payment request timed out.")
            if self.request_status is PaymentRequestStatus.FAILED:
                result = PaymentRequestResult(PaymentRequestStatus.FAILED)
            elif self.request_status is PaymentRequestStatus.UNKNOWN:
                raise GatewayTimeout("Fake payment request outcome is unknown.")
            else:
                authority = f"fake-{payment_id}"
                result = PaymentRequestResult(
                    PaymentRequestStatus.ACCEPTED,
                    authority,
                    f"http://fake-gateway.local/pay/{authority}",
                )
            self._requests[idempotency_key] = result
            return result

    def set_result(
        self,
        authority: str,
        status: GatewayResultStatus,
        amount: int | None = None,
        transaction_id: str | None = None,
    ) -> None:
        self._results[authority] = PaymentVerificationResult(
            status, authority, amount, transaction_id
        )

    def verify_payment(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        if self.verification_timeout:
            raise GatewayTimeout("Fake payment verification timed out.")
        return self._results.get(
            authority,
            PaymentVerificationResult(GatewayResultStatus.UNKNOWN, authority),
        )

    def get_payment_status(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        return self.verify_payment(authority, amount, currency)

    def get_request_status(self, idempotency_key: str) -> PaymentRequestResult:
        return self._requests.get(
            idempotency_key, PaymentRequestResult(PaymentRequestStatus.UNKNOWN)
        )

