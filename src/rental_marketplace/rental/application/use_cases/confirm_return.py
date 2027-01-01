from datetime import datetime, timezone
from uuid import UUID

from rental_marketplace.rental.application.ports.event_publisher import EventPublisher
from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_completed import RentalCompleted


class ConfirmReturn:
    def __init__(self, repository: RentalRepository, event_publisher: EventPublisher):
        self.repository = repository
        self.event_publisher = event_publisher

    def execute(
        self,
        rental_id: UUID,
        owner_id: UUID,
        now: datetime | None = None,
    ) -> Rental:
        if not isinstance(rental_id, UUID) or not isinstance(owner_id, UUID):
            raise TypeError("Rental and owner IDs must be UUIDs.")
        rental = self.repository.get_by_id(rental_id)
        if rental is None:
            raise ValueError("Rental not found.")
        if rental.owner_id != owner_id:
            raise ValueError("Only the owner can confirm return.")
        now = now or datetime.now(timezone.utc)
        rental.confirm_return(now)
        self.repository.update(rental)
        self.event_publisher.publish(
            RentalCompleted(rental.id, rental.owner_id, rental.total_price)
        )
        if now.date() > rental.period.end_date:
            for affected in self.repository.find_confirmed_overlapping(
                rental.advertisement_id,
                rental.period.end_date,
                now.date(),
                rental.id,
            ):
                affected.mark_delivery_failed(now)
                self.repository.update(affected)
                self.event_publisher.publish(
                    RentalDeliveryFailed(
                        affected.id, affected.renter_id, affected.total_price
                    )
                )
        return rental
