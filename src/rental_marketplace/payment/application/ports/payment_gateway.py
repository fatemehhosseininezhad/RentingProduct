from typing import Protocol

from rental_marketplace.payment.application.dto.gateway_result import (
    PaymentRequestResult,
    PaymentVerificationResult,
)


class PaymentGateway(Protocol):
    name: str

    def request_payment(
        self,
        payment_id: str,
        amount: int,
        currency: str,
        idempotency_key: str,
        callback_url: str,
    ) -> PaymentRequestResult:
        ...

    def verify_payment(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        ...

    def get_payment_status(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        ...

    def get_request_status(self, idempotency_key: str) -> PaymentRequestResult:
        ...
