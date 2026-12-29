from uuid import UUID

from rental_marketplace.advertisement.application.dto.image_upload import (
    ImageUpload,
)
from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageTooLarge,
    AdvertisementOwnershipRequired,
    UnsupportedAdvertisementImage,
)
from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement

MAX_IMAGE_FILE_SIZE_BYTES = 5 * 1024 * 1024
_IMAGE_FORMATS = {
    "image/jpeg": ("jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": ("png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/webp": (
        "webp",
        lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    ),
}


class UploadAdvertisementImages:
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
        uploads: list[ImageUpload],
    ) -> Advertisement:
        advertisement = self._get_owned_advertisement(advertisement_id, owner_id)
        if not uploads:
            raise ValueError("At least one image is required.")
        advertisement.ensure_image_capacity(len(uploads))

        formats = [self._validate_upload(upload) for upload in uploads]
        saved_paths: list[str] = []
        try:
            for upload, extension in zip(uploads, formats):
                file_path = self.file_storage.store(upload.content, extension)
                saved_paths.append(file_path)
                advertisement.add_image(file_path)
            self.advertisements.update(advertisement)
        except Exception:
            for file_path in reversed(saved_paths):
                self.file_storage.discard(file_path)
            raise
        return advertisement

    def validate_request(self, advertisement_id: UUID, owner_id: UUID, count: int) -> None:
        advertisement = self._get_owned_advertisement(advertisement_id, owner_id)
        advertisement.ensure_image_capacity(count)

    def _get_owned_advertisement(self, advertisement_id: UUID, owner_id: UUID) -> Advertisement:
        advertisement = self.advertisements.get_by_id(advertisement_id)
        if advertisement is None:
            raise LookupError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise AdvertisementOwnershipRequired(
                "Only the owner can manage advertisement images."
            )
        return advertisement

    @staticmethod
    def _validate_upload(upload: ImageUpload) -> str:
        if len(upload.content) > MAX_IMAGE_FILE_SIZE_BYTES:
            raise AdvertisementImageTooLarge(
                f"Each image must be no larger than {MAX_IMAGE_FILE_SIZE_BYTES} bytes."
            )
        image_format = _IMAGE_FORMATS.get(upload.content_type)
        if image_format is None or not image_format[1](upload.content):
            raise UnsupportedAdvertisementImage(
                "Only JPEG, PNG, and WebP images are supported."
            )
        return image_format[0]
