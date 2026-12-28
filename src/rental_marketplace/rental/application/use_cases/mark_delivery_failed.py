from uuid import UUID

from rental_marketplace.rental.application.ports.event_publisher import EventPublisher
from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed


class MarkDeliveryFailed:
    def __init__(self, repository: RentalRepository, event_publisher: EventPublisher):
        self.repository = repository
        self.event_publisher = event_publisher

    def execute(self, rental_id: UUID, renter_id: UUID) -> Rental:
        if not isinstance(rental_id, UUID) or not isinstance(renter_id, UUID):
            raise TypeError("Rental and renter IDs must be UUIDs.")
        rental = self.repository.get_by_id(rental_id)
        if rental is None:
            raise ValueError("Rental not found.")
        if rental.renter_id != renter_id:
            raise ValueError("Only the renter can report delivery failure.")
        rental.mark_delivery_failed()
        self.repository.update(rental)
        self.event_publisher.publish(
            RentalDeliveryFailed(rental.id, rental.renter_id, rental.total_price)
        )
        return rental
