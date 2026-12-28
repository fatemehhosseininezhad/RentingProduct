from uuid import UUID

from rental_marketplace.payment.application.ports.payment_repository import (
    PaymentRepository,
)
from rental_marketplace.payment.domain.aggregates.payment import Payment

from rental_marketplace.shared.integration_events.payment_succeeded import (
    PaymentSucceeded,
)
from rental_marketplace.payment.application.ports.event_publisher import (
    EventPublisher,
)


class ConfirmPayment:

    def __init__(
        self,
        payment_repository: PaymentRepository,
        event_publisher: EventPublisher,
    ):
        self.payment_repository = payment_repository
        self.event_publisher = event_publisher

    def execute(
        self,
        payment_id: UUID,
        transaction_id: str,
    ) -> Payment:

        if not isinstance(payment_id, UUID):
            raise TypeError("Payment ID must be a UUID.")

        payment = self.payment_repository.get_by_id(payment_id)

        if payment is None:
            raise ValueError("Payment not found.")

        payment.mark_as_paid(transaction_id)
        self.payment_repository.update(payment)

        event = PaymentSucceeded(
            payment_id=payment.id,
            rental_id=payment.rental_id,
            payer_id=payment.payer_id,
            amount=payment.amount,
        )

        self.event_publisher.publish(event)

        return payment
