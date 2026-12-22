from uuid import UUID

from rental_marketplace.rental.application.ports.reservation_lock_repository import (
    ReservationLockRepository,
)


class ReleaseReservationLock:

    def __init__(
        self,
        reservation_lock_repository: ReservationLockRepository,
    ):
        self.reservation_lock_repository = reservation_lock_repository

    def execute(
        self,
        lock_id: UUID,
        renter_id: UUID,
    ) -> None:

        lock = self.reservation_lock_repository.get_by_id(lock_id)

        if lock is None:
            raise ValueError("Reservation lock not found.")

        lock.release(renter_id)

        self.reservation_lock_repository.save(lock)