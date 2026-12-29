from uuid import UUID

from rental_marketplace.advertisement.application.dto.advertisement_image_data import (
    AdvertisementImageData,
)
from rental_marketplace.advertisement.application.ports.advertisement_image_repository import (
    AdvertisementImageRepository,
)


class GetAdvertisementImages:
    def __init__(self, repository: AdvertisementImageRepository):
        self.repository = repository

    def execute(
        self, advertisement_ids: list[UUID]
    ) -> dict[UUID, list[AdvertisementImageData]]:
        return self.repository.get_for_advertisements(advertisement_ids)
