from uuid import UUID

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class SetAdvertisementAvailability:
    def __init__(self, repository: AdvertisementRepository):
        self.repository = repository

    def execute(self, advertisement_id: UUID, owner_id: UUID, available: bool) -> Advertisement:
        if not isinstance(advertisement_id, UUID) or not isinstance(owner_id, UUID):
            raise TypeError("Advertisement and owner IDs must be UUIDs.")
        if not isinstance(available, bool):
            raise TypeError("Availability must be a boolean.")
        advertisement = self.repository.get_by_id(advertisement_id)
        if advertisement is None:
            raise ValueError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise ValueError("Only the owner can update this advertisement.")
        if available:
            advertisement.make_available()
        else:
            advertisement.make_unavailable()
        self.repository.update(advertisement)
        return advertisement
