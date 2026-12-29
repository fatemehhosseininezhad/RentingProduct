
from datetime import datetime, timezone

from rental_marketplace.rental.application.dto.request_rental_dto import (
    RequestRentalDTO,
)
from rental_marketplace.rental.application.exceptions import (
    AdvertisementNotFound,
    AdvertisementUnavailable,
    RentalPeriodExceedsMaximum,
    ReservationConflict,
)
from rental_marketplace.rental.application.ports.advertisement_reader import (
    AdvertisementReader,
)
from rental_marketplace.rental.application.ports.rental_repository import (
    RentalRepository,
)
from rental_marketplace.rental.application.use_cases.acquire_reservation_lock import (
    AcquireReservationLock,
)
from rental_marketplace.rental.application.use_cases.release_reservation_lock import (
    ReleaseReservationLock,
)
from rental_marketplace.rental.domain.aggregates.rental import Rental



class RequestRental:

    def __init__(
        self,
        advertisement_reader: AdvertisementReader,
        rental_repository: RentalRepository,
        acquire_reservation_lock: AcquireReservationLock,
        release_reservation_lock: ReleaseReservationLock,
    ):
        self.advertisement_reader = advertisement_reader
        self.rental_repository = rental_repository
        self.acquire_reservation_lock = acquire_reservation_lock
        self.release_reservation_lock = release_reservation_lock

    def execute(self, request: RequestRentalDTO) -> Rental:

        now = datetime.now(timezone.utc)

        advertisement = self.advertisement_reader.get_by_id(
            request.advertisement_id
        )

        if advertisement is None:
            raise AdvertisementNotFound("Advertisement not found.")

        if not advertisement.is_available:
            raise AdvertisementUnavailable("Advertisement is not available.")

        if request.period.duration_days > advertisement.max_rental_days:
            raise RentalPeriodExceedsMaximum(
                "Rental period exceeds maximum allowed days."
            )

        try:
            reservation_lock = self.acquire_reservation_lock.execute(
                advertisement_id=advertisement.id,
                renter_id=request.renter_id,
                period=request.period,
            )
        except ValueError as error:
            raise ReservationConflict(str(error)) from error

        try:
            has_conflict = self.rental_repository.has_conflicting_rental(
                advertisement_id=advertisement.id,
                period=request.period,
                now=now,
            )

            if has_conflict:
                raise ReservationConflict(
                    "Advertisement is already reserved or rented."
                )

            rental = Rental(
                advertisement_id=advertisement.id,
                reservation_lock_id=reservation_lock.id,
                renter_id=request.renter_id,
                owner_id=advertisement.owner_id,
                period=request.period,
                daily_price=advertisement.daily_price,
                pickup_address=request.pickup_address,
                return_address=request.return_address,
                now=now,
            )

            self.rental_repository.add(rental)

        except Exception:
            self.release_reservation_lock.execute(
                lock_id=reservation_lock.id,
                renter_id=request.renter_id,
            )
            raise

        return rental
