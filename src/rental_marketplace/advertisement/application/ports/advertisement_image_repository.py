from typing import Protocol
from uuid import UUID

from rental_marketplace.advertisement.application.dto.advertisement_image_data import (
    AdvertisementImageData,
)


class AdvertisementImageRepository(Protocol):
    def get_by_id(self, image_id: UUID) -> AdvertisementImageData | None:
        ...

    def get_for_advertisements(
        self, advertisement_ids: list[UUID]
    ) -> dict[UUID, list[AdvertisementImageData]]:
        ...

    def add_many(self, images: list[AdvertisementImageData]) -> None:
        ...

    def delete(self, image_id: UUID) -> None:
        ...
