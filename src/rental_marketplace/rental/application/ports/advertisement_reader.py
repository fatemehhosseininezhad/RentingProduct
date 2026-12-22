from typing import Protocol
from uuid import UUID

from rental_marketplace.rental.application.dto.advertisement_data import (
    AdvertisementData,
)


class AdvertisementReader(Protocol):

    def get_by_id(
        self,
        advertisement_id: UUID,
    ) -> AdvertisementData | None:
        ...