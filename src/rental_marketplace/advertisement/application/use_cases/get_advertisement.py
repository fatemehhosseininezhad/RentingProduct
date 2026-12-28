from uuid import UUID

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class GetAdvertisement:
    def __init__(self, repository: AdvertisementRepository):
        self.repository = repository

    def execute(self, advertisement_id: UUID) -> Advertisement:
        if not isinstance(advertisement_id, UUID):
            raise TypeError("Advertisement ID must be a UUID.")
        advertisement = self.repository.get_by_id(advertisement_id)
        if advertisement is None:
            raise ValueError("Advertisement not found.")
        return advertisement
