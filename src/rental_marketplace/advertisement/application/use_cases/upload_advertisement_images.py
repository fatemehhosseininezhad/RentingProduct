from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.advertisement.application.dto.advertisement_image_data import (
    AdvertisementImageData,
    ImageUpload,
)
from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageLimitExceeded,
    AdvertisementImageTooLarge,
    AdvertisementOwnershipRequired,
    UnsupportedAdvertisementImage,
)
from rental_marketplace.advertisement.application.ports.advertisement_image_repository import (
    AdvertisementImageRepository,
)
from rental_marketplace.advertisement.application.ports.advertisement_repository import (
    AdvertisementRepository,
)
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage

MAX_ADVERTISEMENT_IMAGES = 5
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
        uploads: list[ImageUpload],
    ) -> list[AdvertisementImageData]:
        advertisement = self.advertisements.get_by_id(advertisement_id)
        if advertisement is None:
            raise LookupError("Advertisement not found.")
        if advertisement.owner_id != owner_id:
            raise AdvertisementOwnershipRequired("Only the owner can manage advertisement images.")
        if not uploads:
            raise ValueError("At least one image is required.")

        existing = self.images.get_for_advertisements([advertisement_id]).get(
            advertisement_id, []
        )
        if len(existing) + len(uploads) > MAX_ADVERTISEMENT_IMAGES:
            raise AdvertisementImageLimitExceeded(
                f"An advertisement can have at most {MAX_ADVERTISEMENT_IMAGES} images."
            )

        formats = [self._validate_upload(upload) for upload in uploads]
        next_position = max((image.position for image in existing), default=-1) + 1
        saved_paths: list[str] = []
        created_at = datetime.now(timezone.utc)
        image_data = []
        try:
            for offset, (upload, extension) in enumerate(zip(uploads, formats)):
                file_path = self.file_storage.store(upload.content, extension)
                saved_paths.append(file_path)
                image_data.append(
                    AdvertisementImageData(
                        uuid4(),
                        advertisement_id,
                        file_path,
                        next_position + offset,
                        created_at,
                    )
                )
            self.images.add_many(image_data)
        except Exception:
            for file_path in reversed(saved_paths):
                self.file_storage.delete(file_path)
            raise
        return image_data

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
