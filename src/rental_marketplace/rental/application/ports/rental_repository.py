from datetime import datetime
from typing import Protocol
from uuid import UUID

from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod


class RentalRepository(Protocol):

    def has_conflicting_rental(
        self,
        advertisement_id: UUID,
        period: RentalPeriod,
        now: datetime,
    ) -> bool:
        ...

    def add(
        self,
        rental: Rental,
    ) -> None:
        ...

    def get_by_id(self, rental_id: UUID) -> Rental | None:
        ...

    def update(self, rental: Rental) -> None:
        ...

