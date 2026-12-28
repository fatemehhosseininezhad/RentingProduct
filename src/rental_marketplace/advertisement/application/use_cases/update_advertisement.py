from uuid import UUID

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.shared.domain.value_objects.money import Money


class UpdateAdvertisement:
    def __init__(self, repository: AdvertisementRepository):
        self.repository = repository

    def execute(
        self,
        advertisement_id: UUID,
        owner_id: UUID,
        title: str,
        description: str,
        daily_price: Money,
        max_rental_days: int,
    ) -> Advertisement:
        if not isinstance(advertisement_id, UUID) or not isinstance(owner_id, UUID):
            raise TypeError("Advertisement and owner IDs must be UUIDs.")
        advertisement = self.repository.get_by_id(advertisement_id)
        if advertisement is None:
            raise ValueError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise ValueError("Only the owner can update this advertisement.")
        advertisement.update_details(title, description)
        advertisement.change_price(daily_price)
        advertisement.change_max_rental_days(max_rental_days)
        self.repository.update(advertisement)
        return advertisement
