from uuid import UUID

from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageNotFound,
    AdvertisementOwnershipRequired,
)
from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class DeleteAdvertisementImage:
    def __init__(
        self,
        advertisements: AdvertisementRepository,
        file_storage: FileStorage,
    ) -> None:
        self.advertisements = advertisements
        self.file_storage = file_storage

    def execute(
        self,
        advertisement_id: UUID,
        owner_id: UUID,
        image_id: UUID,
    ) -> Advertisement:
        advertisement = self.advertisements.get_by_id(advertisement_id)
        if advertisement is None:
            raise LookupError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise AdvertisementOwnershipRequired(
                "Only the owner can manage advertisement images."
            )

        try:
            image = advertisement.remove_image(image_id)
        except ValueError as error:
            raise AdvertisementImageNotFound("Advertisement image not found.") from error

        self.advertisements.update(advertisement)
        self.file_storage.schedule_delete(image.storage_key)
        return advertisement
