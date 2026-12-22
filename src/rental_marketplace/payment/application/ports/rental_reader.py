
from typing import Protocol
from uuid import UUID

from rental_marketplace.payment.application.dto.rental_data import RentalData


class RentalReader(Protocol):

    def get_by_id(self, rental_id: UUID) -> RentalData | None:
        ...
