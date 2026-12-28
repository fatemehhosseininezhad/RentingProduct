from uuid import UUID

from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental


class RequestReturn:
    def __init__(self, repository: RentalRepository):
        self.repository = repository

    def execute(self, rental_id: UUID, renter_id: UUID) -> Rental:
        if not isinstance(rental_id, UUID) or not isinstance(renter_id, UUID):
            raise TypeError("Rental and renter IDs must be UUIDs.")
        rental = self.repository.get_by_id(rental_id)
        if rental is None:
            raise ValueError("Rental not found.")
        if rental.renter_id != renter_id:
            raise ValueError("Only the renter can request return.")
        rental.request_return()
        self.repository.update(rental)
        return rental
