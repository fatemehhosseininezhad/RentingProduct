
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.rental.policies.rental_policy import RentalPolicy


class Rental:

    def __init__(
        self,
        advertisement_id: UUID,
        reservation_lock_id: UUID,
        renter_id: UUID,
        owner_id: UUID,
        period: RentalPeriod,
        daily_price: Money,
        pickup_address: Address,
        return_address: Address,
        now: datetime | None = None,
    ):
        self._validate_constructor(
            advertisement_id=advertisement_id,
            reservation_lock_id=reservation_lock_id,
            renter_id=renter_id,
            owner_id=owner_id,
            period=period,
            daily_price=daily_price,
            pickup_address=pickup_address,
            return_address=return_address,
        )

        now = self._validate_now(now)

        if renter_id == owner_id:
            raise ValueError("Renter and owner cannot be the same user.")

        self._id = uuid4()
        self._advertisement_id = advertisement_id
        self._reservation_lock_id = reservation_lock_id
        self._renter_id = renter_id
        self._owner_id = owner_id
        self._period = period
        self._daily_price = daily_price
        self._pickup_address = pickup_address
        self._return_address = return_address

        self._total_price = Money(
            amount=daily_price.amount * period.duration_days,
            currency=daily_price.currency,
        )

        self._created_at = now
        self._expires_at = now + timedelta(
            minutes=RentalPolicy.PAYMENT_HOLD_MINUTES
        )

        self._status = RentalStatus.PENDING_PAYMENT
        self._payment_id = None

        self._picked_up_at = None
        self._return_requested_at = None
        self._delivery_failed_at = None
        self._returned_at = None
        self._cancelled_at = None

    @staticmethod
    def _validate_constructor(
        advertisement_id: UUID,
        reservation_lock_id: UUID,
        renter_id: UUID,
        owner_id: UUID,
        period: RentalPeriod,
        daily_price: Money,
        pickup_address: Address,
        return_address: Address,
    ) -> None:

        if not isinstance(advertisement_id, UUID):
            raise TypeError("Advertisement ID must be a UUID.")

        if not isinstance(reservation_lock_id, UUID):
            raise TypeError("Reservation lock ID must be a UUID.")

        if not isinstance(renter_id, UUID):
            raise TypeError("Renter ID must be a UUID.")

        if not isinstance(owner_id, UUID):
            raise TypeError("Owner ID must be a UUID.")

        if not isinstance(period, RentalPeriod):
            raise TypeError("Period must be a RentalPeriod.")

        if not isinstance(daily_price, Money):
            raise TypeError("Daily price must be a Money object.")

        if not isinstance(pickup_address, Address):
            raise TypeError("Pickup address must be an Address object.")

        if not isinstance(return_address, Address):
            raise TypeError("Return address must be an Address object.")

    @staticmethod
    def _validate_now(now: datetime | None = None) -> datetime:
        if now is None:
            return datetime.now(timezone.utc)

        if not isinstance(now, datetime):
            raise TypeError("Timestamp must be a datetime object.")

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Datetime must be timezone-aware.")

        return now

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def advertisement_id(self) -> UUID:
        return self._advertisement_id

    @property
    def reservation_lock_id(self) -> UUID:
        return self._reservation_lock_id

    @property
    def renter_id(self) -> UUID:
        return self._renter_id

    @property
    def owner_id(self) -> UUID:
        return self._owner_id

    @property
    def period(self) -> RentalPeriod:
        return self._period

    @property
    def daily_price(self) -> Money:
        return self._daily_price

    @property
    def total_price(self) -> Money:
        return self._total_price

    @property
    def status(self) -> RentalStatus:
        return self._status

    @property
    def payment_id(self) -> UUID | None:
        return self._payment_id

    @property
    def pickup_address(self) -> Address:
        return self._pickup_address

    @property
    def return_address(self) -> Address:
        return self._return_address

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    @property
    def picked_up_at(self) -> datetime | None:
        return self._picked_up_at

    @property
    def return_requested_at(self) -> datetime | None:
        return self._return_requested_at

    @property
    def delivery_failed_at(self) -> datetime | None:
        return self._delivery_failed_at

    @property
    def returned_at(self) -> datetime | None:
        return self._returned_at

    @property
    def cancelled_at(self) -> datetime | None:
        return self._cancelled_at

    def confirm_payment(
        self,
        now: datetime | None = None,
        payment_id: UUID | None = None,
    ) -> None:

        if payment_id is not None and not isinstance(payment_id, UUID):
            raise TypeError("Payment ID must be a UUID.")

        if (
            self._status == RentalStatus.CONFIRMED
            and payment_id is not None
            and self._payment_id == payment_id
        ):
            return

        if self._status != RentalStatus.PENDING_PAYMENT:
            raise ValueError("Rental is not waiting for payment.")

        now = self._validate_now(now)

        if now < self._created_at:
            raise ValueError("Payment time cannot be before rental creation.")

        if now >= self._expires_at:
            raise ValueError("Payment hold has expired.")

        self._status = RentalStatus.CONFIRMED
        self._payment_id = payment_id

    def expire(
        self,
        now: datetime | None = None,
        payment_id: UUID | None = None,
    ) -> None:

        if payment_id is not None and not isinstance(payment_id, UUID):
            raise TypeError("Payment ID must be a UUID.")

        if self._status == RentalStatus.EXPIRED and payment_id is not None:
            now = self._validate_now(now)
            if now < self._expires_at:
                raise ValueError("Payment hold has not expired yet.")
            if self._payment_id is None:
                self._payment_id = payment_id
                return
            if self._payment_id == payment_id:
                return
            raise ValueError("Rental already has a different payment.")

        if self._status != RentalStatus.PENDING_PAYMENT:
            raise ValueError("Only pending rentals can expire.")

        now = self._validate_now(now)

        if now < self._expires_at:
            raise ValueError("Payment hold has not expired yet.")

        self._status = RentalStatus.EXPIRED
        self._payment_id = payment_id

    def cancel(
        self,
        renter_id: UUID,
        now: datetime | None = None,
    ) -> None:

        if self._status != RentalStatus.PENDING_PAYMENT:
            raise ValueError("Only pending rentals can be cancelled.")

        if not isinstance(renter_id, UUID):
            raise TypeError("Renter ID must be a UUID.")

        if renter_id != self._renter_id:
            raise ValueError("Only the renter can cancel this rental.")

        now = self._validate_now(now)

        if now < self._created_at:
            raise ValueError("Cancellation time cannot be before rental creation.")

        if now >= self._expires_at:
            raise ValueError("Payment hold has expired.")

        self._cancelled_at = now
        self._status = RentalStatus.CANCELLED

    def confirm_receipt(
        self,
        now: datetime | None = None,
    ) -> None:

        if self._status != RentalStatus.CONFIRMED:
            raise ValueError("Rental is not confirmed.")

        now = self._validate_now(now)

        if now < self._created_at:
            raise ValueError("Pickup time cannot be before rental creation.")

        self._picked_up_at = now
        self._status = RentalStatus.ACTIVE

    def request_return(
        self,
        now: datetime | None = None,
    ) -> None:

        if self._status != RentalStatus.ACTIVE:
            raise ValueError("Rental is not active.")

        now = self._validate_now(now)

        if now < self._picked_up_at:
            raise ValueError("Return request cannot be before pickup.")

        self._return_requested_at = now
        self._status = RentalStatus.RETURN_PENDING

    def confirm_return(
        self,
        now: datetime | None = None,
    ) -> None:

        if self._status != RentalStatus.RETURN_PENDING:
            raise ValueError("Item return is not pending.")

        now = self._validate_now(now)

        if now < self._return_requested_at:
            raise ValueError("Return time cannot be before return request.")

        self._returned_at = now
        self._status = RentalStatus.COMPLETED

    def mark_delivery_failed(
        self,
        now: datetime | None = None,
    ) -> None:

        if self._status != RentalStatus.CONFIRMED:
            raise ValueError(
                "Only confirmed rentals can have delivery failure."
            )

        now = self._validate_now(now)

        if now < self._created_at:
            raise ValueError(
                "Delivery failure time cannot be before rental creation."
            )

        self._delivery_failed_at = now
        self._status = RentalStatus.DELIVERY_FAILED
