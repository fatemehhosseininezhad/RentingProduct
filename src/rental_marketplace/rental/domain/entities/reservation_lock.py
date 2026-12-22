from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.rental.policies.reservation_policy import ReservationPolicy


class ReservationLock:

    def __init__(
        self,
        advertisement_id: UUID,
        renter_id: UUID,
        period: RentalPeriod,
        now: datetime | None = None,
    ):
        if not isinstance(advertisement_id, UUID):
            raise TypeError("Advertisement ID must be a UUID.")

        if not isinstance(renter_id, UUID):
            raise TypeError("Renter ID must be a UUID.")

        if not isinstance(period, RentalPeriod):
            raise TypeError("Period must be a RentalPeriod.")

        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Datetime must be timezone-aware.")

        self._id = uuid4()
        self._advertisement_id = advertisement_id
        self._renter_id = renter_id
        self._period = period
        self._created_at = now
        self._expires_at = now + timedelta(
            minutes=ReservationPolicy.LOCK_DURATION_MINUTES
        )
        self._released_at = None

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def advertisement_id(self) -> UUID:
        return self._advertisement_id

    @property
    def renter_id(self) -> UUID:
        return self._renter_id

    @property
    def period(self) -> RentalPeriod:
        return self._period

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    @property
    def released_at(self) -> datetime | None:
        return self._released_at

    def is_active(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Datetime must be timezone-aware.")

        return (
            self._released_at is None
            and now < self._expires_at
        )

    def overlaps(self, period: RentalPeriod) -> bool:
        if not isinstance(period, RentalPeriod):
            raise TypeError("Period must be a RentalPeriod.")

        return self._period.overlaps(period)

    def release(
        self,
        renter_id: UUID,
        now: datetime | None = None,
    ) -> None:
        if renter_id != self._renter_id:
            raise ValueError("Only the lock owner can release it.")

        if self._released_at is not None:
            raise ValueError("Reservation lock has already been released.")

        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Datetime must be timezone-aware.")

        self._released_at = now