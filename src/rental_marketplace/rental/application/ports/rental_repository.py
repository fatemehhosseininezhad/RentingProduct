from datetime import date, datetime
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

    def get_for_user(
        self, user_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Rental]:
        ...

    def find_confirmed_overlapping(
        self,
        advertisement_id: UUID,
        start_date: date,
        end_date: date,
        exclude_rental_id: UUID,
    ) -> list[Rental]:
        ...

    def update(self, rental: Rental) -> None:
        ...

