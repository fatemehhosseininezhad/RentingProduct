from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.advertisement.domain.entities.advertisement_image import (
    AdvertisementImage,
)
from rental_marketplace.advertisement.domain.enums.advertisement_status import (
    AdvertisementStatus,
)


class Advertisement:
    MAX_IMAGES = 5

    def __init__(
        self,
        owner_id: UUID,
        title: str,
        description: str,
        daily_price: Money,
        max_rental_days: int,
    ):
        self._validate_title(title)
        self._validate_description(description)
        self._validate_daily_price(daily_price)
        self._validate_max_rental_days(max_rental_days)
        self._id = uuid4()
        self._owner_id = owner_id
        self._title = title.strip()
        self._description = description.strip()
        self._daily_price = daily_price
        self._max_rental_days = max_rental_days
        self._status = AdvertisementStatus.ACTIVE
        self._created_at = datetime.now(timezone.utc)
        self._images: list[AdvertisementImage] = []


    @property
    def id(self) -> UUID:
        return self._id

    @property
    def owner_id(self) -> UUID:
        return self._owner_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def description(self) -> str:
        return self._description

    @property
    def daily_price(self) -> Money:
        return self._daily_price

    @property
    def max_rental_days(self) -> int:
        return self._max_rental_days

    @property
    def status(self) -> AdvertisementStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def images(self) -> tuple[AdvertisementImage, ...]:
        return tuple(self._images)

    def add_image(self, storage_key: str) -> AdvertisementImage:
        self.ensure_image_capacity(1)
        image = AdvertisementImage(self._id, storage_key, len(self._images))
        self._images.append(image)
        return image

    def ensure_image_capacity(self, count: int) -> None:
        if not isinstance(count, int) or isinstance(count, bool):
            raise TypeError("Image count must be an integer.")
        if count < 0:
            raise ValueError("Image count cannot be negative.")
        if len(self._images) + count > self.MAX_IMAGES:
            raise ValueError(f"An advertisement can have at most {self.MAX_IMAGES} images.")

    def remove_image(self, image_id: UUID) -> AdvertisementImage:
        for index, image in enumerate(self._images):
            if image.id == image_id:
                removed = self._images.pop(index)
                for position, remaining in enumerate(self._images):
                    remaining._move_to_position(position)
                return removed
        raise ValueError("Advertisement image not found.")

    def _restore_images(self, images: list[AdvertisementImage]) -> None:
        if len(images) > self.MAX_IMAGES:
            raise ValueError(f"An advertisement can have at most {self.MAX_IMAGES} images.")
        if any(image.advertisement_id != self._id for image in images):
            raise ValueError("Advertisement image belongs to another advertisement.")
        ordered = sorted(images, key=lambda image: image.position)
        if [image.position for image in ordered] != list(range(len(ordered))):
            raise ValueError("Advertisement image positions must be unique and sequential.")
        self._images = ordered


    @staticmethod
    def _validate_title(title: str) -> None:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Title cannot be empty.")

    @staticmethod
    def _validate_description(description: str) -> None:
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Description cannot be empty.")

    @staticmethod
    def _validate_daily_price(daily_price: Money) -> None:
        if not isinstance(daily_price, Money):
            raise TypeError("Daily price must be a Money object.")

        if daily_price.amount <= 0:
            raise ValueError("Daily price must be positive.")

    @staticmethod
    def _validate_max_rental_days(max_rental_days: int) -> None:
        if (
            not isinstance(max_rental_days, int)
            or isinstance(max_rental_days, bool)
        ):
            raise TypeError("Maximum rental days must be an integer.")

        if max_rental_days <= 0:
            raise ValueError("Maximum rental days must be positive.")

    def change_price(self, new_price: Money) -> None:
        self._validate_daily_price(new_price)
        self._daily_price = new_price

    def change_max_rental_days(self, new_max_rental_days: int) -> None:
        self._validate_max_rental_days(new_max_rental_days)
        self._max_rental_days = new_max_rental_days

    def update_details(
        self,
        title: str,
        description: str,
    ) -> None:
        self._validate_title(title)
        self._validate_description(description)

        self._title = title.strip()
        self._description = description.strip()

    def make_unavailable(self) -> None:
        if self._status != AdvertisementStatus.ACTIVE:
            raise ValueError("Advertisement is not active.")

        self._status = AdvertisementStatus.UNAVAILABLE

    def make_available(self) -> None:
        if self._status != AdvertisementStatus.UNAVAILABLE:
            raise ValueError("Advertisement is not unavailable.")

        self._status = AdvertisementStatus.ACTIVE
