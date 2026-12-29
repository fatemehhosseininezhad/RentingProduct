from uuid import UUID
from typing import Protocol

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class AdvertisementRepository(Protocol):
    def add(self, advertisement: Advertisement) -> None:
        ...

    def get_by_id(self, advertisement_id: UUID) -> Advertisement | None:
        ...

    def get_active(
        self, title: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        ...

    def get_by_owner_id(
        self, owner_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        ...

    def update(self, advertisement: Advertisement) -> None:
        ...
