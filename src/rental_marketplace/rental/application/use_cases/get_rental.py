from uuid import UUID

from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental


class GetRental:
    def __init__(self, repository: RentalRepository):
        self.repository = repository

    def execute(self, rental_id: UUID) -> Rental:
        if not isinstance(rental_id, UUID):
            raise TypeError("Rental ID must be a UUID.")
        rental = self.repository.get_by_id(rental_id)
        if rental is None:
            raise LookupError("Rental not found.")
        return rental
