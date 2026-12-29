from uuid import UUID

from rental_marketplace.rental.application.ports.rental_repository import RentalRepository
from rental_marketplace.rental.domain.aggregates.rental import Rental


class GetUserRentals:
    def __init__(self, repository: RentalRepository):
        self.repository = repository

    def execute(self, user_id: UUID, limit: int = 50, offset: int = 0) -> list[Rental]:
        if not isinstance(user_id, UUID):
            raise TypeError("User ID must be a UUID.")
        return self.repository.get_for_user(user_id, limit, offset)
