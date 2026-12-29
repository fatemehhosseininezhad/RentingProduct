from dataclasses import dataclass


@dataclass(frozen=True)
class AdvertisementPolicy:
    max_images: int

    def __post_init__(self) -> None:
        if not isinstance(self.max_images, int) or isinstance(self.max_images, bool):
            raise TypeError("Maximum advertisement images must be an integer.")
        if self.max_images <= 0:
            raise ValueError("Maximum advertisement images must be positive.")
