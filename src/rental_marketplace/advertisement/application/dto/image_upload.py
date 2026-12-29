from dataclasses import dataclass


@dataclass(frozen=True)
class ImageUpload:
    content: bytes
    content_type: str
