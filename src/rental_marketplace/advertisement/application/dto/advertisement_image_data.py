from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class AdvertisementImageData:
    id: UUID
    advertisement_id: UUID
    file_path: str
    position: int
    created_at: datetime


@dataclass(frozen=True)
class ImageUpload:
    content: bytes
    content_type: str
