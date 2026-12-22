from typing import Protocol
from uuid import UUID

from rental_marketplace.rental.domain.entities.reservation_lock import ReservationLock


class ReservationLockRepository(Protocol):

    def try_acquire(self, lock: ReservationLock) -> bool:
        ...

    def get_by_id(self, lock_id: UUID) -> ReservationLock | None:
        ...

    def save(self, lock: ReservationLock) -> None:
        ...