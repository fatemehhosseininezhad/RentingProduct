from datetime import datetime
from uuid import UUID

from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental


class ExpireRental:
    def __init__(self, repository: RentalRepository):
        self.repository = repository

    def execute(self, rental_id: UUID, now: datetime | None = None) -> Rental:
        if not isinstance(rental_id, UUID):
            raise TypeError("Rental ID must be a UUID.")
        rental = self.repository.get_by_id(rental_id)
        if rental is None:
            raise ValueError("Rental not found.")
        rental.expire(now)
        self.repository.update(rental)
        return rental
