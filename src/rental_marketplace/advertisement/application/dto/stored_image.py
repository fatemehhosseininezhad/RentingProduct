from dataclasses import dataclass


@dataclass(frozen=True)
class StoredImage:
    content: bytes
    content_type: str
