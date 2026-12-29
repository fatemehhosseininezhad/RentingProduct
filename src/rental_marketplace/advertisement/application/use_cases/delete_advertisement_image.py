from uuid import UUID

from rental_marketplace.advertisement.application.dto.advertisement_image_data import (
    AdvertisementImageData,
)
from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageNotFound,
    AdvertisementOwnershipRequired,
)
from rental_marketplace.advertisement.application.ports.advertisement_image_repository import (
    AdvertisementImageRepository,
)
from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage


class DeleteAdvertisementImage:
    def __init__(
        self,
        advertisements: AdvertisementRepository,
        images: AdvertisementImageRepository,
        file_storage: FileStorage,
    ):
        self.advertisements = advertisements
        self.images = images
        self.file_storage = file_storage

    def execute(
        self,
        advertisement_id: UUID,
        owner_id: UUID,
        image_id: UUID,
    ) -> AdvertisementImageData:
        advertisement = self.advertisements.get_by_id(advertisement_id)
        if advertisement is None:
            raise LookupError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise AdvertisementOwnershipRequired(
                "Only the owner can manage advertisement images."
            )

        image = self.images.get_by_id(image_id)
        if image is None or image.advertisement_id != advertisement_id:
            raise AdvertisementImageNotFound("Advertisement image not found.")

        self.images.delete(image.id)
        self.file_storage.delete(image.file_path)
        return image
