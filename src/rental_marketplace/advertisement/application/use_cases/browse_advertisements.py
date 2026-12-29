from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class BrowseAdvertisements:
    def __init__(self, repository: AdvertisementRepository):
        self.repository = repository

    def execute(
        self, title: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        return self.repository.get_active(title, limit, offset)
