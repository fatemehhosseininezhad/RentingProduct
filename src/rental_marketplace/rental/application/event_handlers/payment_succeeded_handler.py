from datetime import datetime, timezone

from rental_marketplace.rental.application.ports.event_publisher import EventPublisher
from rental_marketplace.rental.application.ports.rental_repository import (
    RentalRepository,
)
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.shared.integration_events.payment_succeeded import (
    PaymentSucceeded,
)
from rental_marketplace.shared.integration_events.rental_payment_rejected import (
    RentalPaymentRejected,
)


class PaymentSucceededHandler:
    def __init__(
        self,
        rental_repository: RentalRepository,
        event_publisher: EventPublisher,
    ):
        self.rental_repository = rental_repository
        self.event_publisher = event_publisher

    def handle(
        self,
        event: PaymentSucceeded,
        now: datetime | None = None,
    ) -> None:
        rental = self.rental_repository.get_by_id(event.rental_id)

        if rental is None:
            raise ValueError("Rental not found.")

        if rental.renter_id != event.payer_id:
            raise ValueError("Payment payer does not match rental renter.")

        if rental.payment_id == event.payment_id:
            return

        now = now or datetime.now(timezone.utc)

        if rental.status is RentalStatus.EXPIRED:
            rental.expire(now, event.payment_id)
            self.rental_repository.update(rental)
            self._publish_rejection(event, rental)
            return

        if (
            rental.status is RentalStatus.PENDING_PAYMENT
            and now >= rental.expires_at
        ):
            rental.expire(now, event.payment_id)
            self.rental_repository.update(rental)
            self._publish_rejection(event, rental)
            return

        rental.confirm_payment(now, event.payment_id)

        self.rental_repository.update(rental)

    def _publish_rejection(self, event: PaymentSucceeded, rental: Rental) -> None:
        self.event_publisher.publish(
            RentalPaymentRejected(
                payment_id=event.payment_id,
                rental_id=rental.id,
                renter_id=rental.renter_id,
                amount=event.amount,
            )
        )
