from uuid import UUID

from rental_marketplace.advertisement.application.dto.stored_image import StoredImage
from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageFileNotFound,
    AdvertisementImageNotFound,
)
from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage


class GetAdvertisementImage:
    def __init__(self, advertisements: AdvertisementRepository, file_storage: FileStorage):
        self.advertisements = advertisements
        self.file_storage = file_storage

    def execute(self, advertisement_id: UUID, image_id: UUID) -> StoredImage:
        advertisement = self.advertisements.get_by_id(advertisement_id)
        if advertisement is None:
            raise LookupError("Advertisement not found.")
        image = next((image for image in advertisement.images if image.id == image_id), None)
        if image is None:
            raise AdvertisementImageNotFound("Advertisement image not found.")
        try:
            content, content_type = self.file_storage.read(image.storage_key)
        except FileNotFoundError as error:
            raise AdvertisementImageFileNotFound(
                "Advertisement image file not found."
            ) from error
        return StoredImage(content, content_type)
