from typing import Protocol

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class AdvertisementRepository(Protocol):
    def add(self, advertisement: Advertisement) -> None:
        ...
