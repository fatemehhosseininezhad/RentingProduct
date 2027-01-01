from uuid import UUID

from rental_marketplace.payment.application.dto.gateway_result import (
    GatewayResultStatus,
    GatewayTimeout,
    GatewayUnavailable,
)
from rental_marketplace.payment.application.exceptions import PaymentNotFound
from rental_marketplace.payment.application.ports.event_publisher import EventPublisher
from rental_marketplace.payment.application.ports.payment_gateway import PaymentGateway
from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded


class PaymentVerificationMismatch(ValueError):
    pass


class VerifyPayment:
    def __init__(
        self,
        repository: PaymentRepository,
        gateway: PaymentGateway,
        event_publisher: EventPublisher,
    ):
        self.repository = repository
        self.gateway = gateway
        self.event_publisher = event_publisher

    def execute(self, authority: str) -> Payment:
        payment = self.repository.get_by_gateway_authority(authority)
        if payment is None:
            raise PaymentNotFound("Payment not found.")
        if payment.status.value == "succeeded":
            return payment
        self.repository.commit()
        try:
            result = self.gateway.verify_payment(
                authority, payment.amount.amount, payment.amount.currency
            )
        except (GatewayTimeout, GatewayUnavailable):
            payment.mark_unknown()
            self.repository.update_if_status(
                payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
            )
            self.repository.commit()
            return self.repository.get_by_id(payment.id) or payment
        return self._apply(payment, result)

    def reconcile_one(self, payment: Payment) -> Payment:
        if payment.gateway_authority is None:
            return payment
        try:
            self.repository.commit()
            result = self.gateway.get_payment_status(
                payment.gateway_authority,
                payment.amount.amount,
                payment.amount.currency,
            )
        except (GatewayTimeout, GatewayUnavailable):
            payment.mark_unknown()
            self.repository.update_if_status(
                payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
            )
            self.repository.commit()
            return payment
        return self._apply(payment, result)

    def _apply(self, payment: Payment, result) -> Payment:
        if result.authority != payment.gateway_authority:
            payment.mark_unknown()
            self.repository.update_if_status(
                payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
            )
            self.repository.commit()
            current = self.repository.get_by_id(payment.id)
            if current and current.status is PaymentStatus.SUCCEEDED:
                return current
            raise PaymentVerificationMismatch("Verified authority does not match payment.")
        if result.status is GatewayResultStatus.SUCCEEDED:
            if result.amount != payment.amount.amount or not result.transaction_id:
                payment.mark_unknown()
                self.repository.update_if_status(
                    payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
                )
                self.repository.commit()
                current = self.repository.get_by_id(payment.id)
                if current and current.status is PaymentStatus.SUCCEEDED:
                    return current
                raise PaymentVerificationMismatch("Verified payment amount or reference did not match.")
            payment.mark_succeeded(result.transaction_id)
            if self.repository.update_if_status(
                payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
            ):
                self.event_publisher.publish(
                    PaymentSucceeded(payment.id, payment.rental_id, payment.payer_id, payment.amount)
                )
            else:
                current = self.repository.get_by_id(payment.id)
                if current is not None:
                    return current
        elif result.status is GatewayResultStatus.FAILED:
            payment.mark_failed()
            if not self.repository.update_if_status(
                payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
            ):
                current = self.repository.get_by_id(payment.id)
                if current is not None:
                    return current
        else:
            if payment.status in (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN):
                payment.mark_unknown()
                self.repository.update_if_status(
                    payment, (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN)
                )
        self.repository.commit()
        return payment
