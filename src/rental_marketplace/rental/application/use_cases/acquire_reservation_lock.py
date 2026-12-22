from uuid import UUID

from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.rental.domain.entities.reservation_lock import ReservationLock
from rental_marketplace.rental.application.ports.reservation_lock_repository import (
    ReservationLockRepository,
)


class AcquireReservationLock:

    def __init__(
        self,
        reservation_lock_repository: ReservationLockRepository,
    ):
        self.reservation_lock_repository = reservation_lock_repository

    def execute(
        self,
        advertisement_id: UUID,
        renter_id: UUID,
        period: RentalPeriod,
    ) -> ReservationLock:

        lock = ReservationLock(
            advertisement_id=advertisement_id,
            renter_id=renter_id,
            period=period,
        )

        acquired = self.reservation_lock_repository.try_acquire(lock)

        if not acquired:
            raise ValueError("This rental period is already reserved.")

        return lock