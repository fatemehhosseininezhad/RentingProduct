from uuid import UUID

from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class GetUserAdvertisements:
    def __init__(self, repository: AdvertisementRepository):
        self.repository = repository

    def execute(
        self, owner_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        if not isinstance(owner_id, UUID):
            raise TypeError("Owner ID must be a UUID.")
        return self.repository.get_by_owner_id(owner_id, limit, offset)
