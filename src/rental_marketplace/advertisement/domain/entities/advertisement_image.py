from datetime import datetime, timezone
from uuid import UUID, uuid4


class AdvertisementImage:
    def __init__(self, advertisement_id: UUID, storage_key: str, position: int):
        self._validate(advertisement_id, storage_key, position)
        self._id = uuid4()
        self._advertisement_id = advertisement_id
        self._storage_key = storage_key
        self._position = position
        self._created_at = datetime.now(timezone.utc)

    @classmethod
    def reconstitute(
        cls,
        image_id: UUID,
        advertisement_id: UUID,
        storage_key: str,
        position: int,
        created_at: datetime,
    ) -> "AdvertisementImage":
        cls._validate(advertisement_id, storage_key, position)
        if not isinstance(image_id, UUID):
            raise TypeError("Image ID must be a UUID.")
        if not isinstance(created_at, datetime):
            raise TypeError("Image creation time must be a datetime.")
        image = cls.__new__(cls)
        image._id = image_id
        image._advertisement_id = advertisement_id
        image._storage_key = storage_key
        image._position = position
        image._created_at = created_at
        return image

    @staticmethod
    def _validate(advertisement_id: UUID, storage_key: str, position: int) -> None:
        if not isinstance(advertisement_id, UUID):
            raise TypeError("Advertisement ID must be a UUID.")
        if not isinstance(storage_key, str) or not storage_key.strip():
            raise ValueError("Image storage key cannot be empty.")
        if not isinstance(position, int) or isinstance(position, bool):
            raise TypeError("Image position must be an integer.")
        if position < 0:
            raise ValueError("Image position cannot be negative.")

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def advertisement_id(self) -> UUID:
        return self._advertisement_id

    @property
    def storage_key(self) -> str:
        return self._storage_key

    @property
    def position(self) -> int:
        return self._position

    @property
    def created_at(self) -> datetime:
        return self._created_at

    def _move_to_position(self, position: int) -> None:
        self._validate(self._advertisement_id, self._storage_key, position)
        self._position = position
