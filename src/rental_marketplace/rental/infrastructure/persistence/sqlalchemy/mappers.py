from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import RentalModel
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc

from rental_marketplace.rental.domain.entities.reservation_lock import (
    ReservationLock,
)
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import (
    ReservationLockModel,
)
from rental_marketplace.shared.domain.value_objects.rental_period import (
    RentalPeriod,
)


class RentalMapper:

    @staticmethod
    def to_model(rental: Rental) -> RentalModel:
        return RentalModel(
            id=rental.id,
            advertisement_id=rental.advertisement_id,
            reservation_lock_id=rental.reservation_lock_id,
            renter_id=rental.renter_id,
            payment_id=rental.payment_id,
            owner_id=rental.owner_id,

            start_date=rental.period.start_date,
            end_date=rental.period.end_date,

            daily_price_amount=rental.daily_price.amount,
            daily_price_currency=rental.daily_price.currency,

            total_price_amount=rental.total_price.amount,
            total_price_currency=rental.total_price.currency,

            pickup_country=rental.pickup_address.country,
            pickup_city=rental.pickup_address.city,
            pickup_street=rental.pickup_address.street,
            pickup_postal_code=rental.pickup_address.postal_code,

            return_country=rental.return_address.country,
            return_city=rental.return_address.city,
            return_street=rental.return_address.street,
            return_postal_code=rental.return_address.postal_code,

            status=rental.status.value,
            created_at=rental.created_at,
            expires_at=rental.expires_at,
            picked_up_at=rental.picked_up_at,
            return_requested_at=rental.return_requested_at,
            delivery_failed_at=rental.delivery_failed_at,
            returned_at=rental.returned_at,
            cancelled_at=rental.cancelled_at,
        )

    @staticmethod
    def to_domain(model: RentalModel) -> Rental:
        rental = Rental.__new__(Rental)

        rental._id = model.id
        rental._advertisement_id = model.advertisement_id
        rental._reservation_lock_id = model.reservation_lock_id
        rental._renter_id = model.renter_id
        rental._payment_id = model.payment_id
        rental._owner_id = model.owner_id

        rental._period = RentalPeriod(
            start_date=model.start_date,
            end_date=model.end_date,
        )

        rental._daily_price = Money(
            amount=model.daily_price_amount,
            currency=model.daily_price_currency,
        )

        rental._total_price = Money(
            amount=model.total_price_amount,
            currency=model.total_price_currency,
        )

        rental._pickup_address = Address(
            country=model.pickup_country,
            city=model.pickup_city,
            street=model.pickup_street,
            postal_code=model.pickup_postal_code,
        )

        rental._return_address = Address(
            country=model.return_country,
            city=model.return_city,
            street=model.return_street,
            postal_code=model.return_postal_code,
        )

        rental._status = RentalStatus(model.status)

        rental._created_at = restore_utc(model.created_at)
        rental._expires_at = restore_utc(model.expires_at)
        rental._picked_up_at = restore_utc(model.picked_up_at)
        rental._return_requested_at = restore_utc(model.return_requested_at)
        rental._delivery_failed_at = restore_utc(model.delivery_failed_at)
        rental._returned_at = restore_utc(model.returned_at)
        rental._cancelled_at = restore_utc(model.cancelled_at)

        return rental


class ReservationLockMapper:

    @staticmethod
    def to_model(lock: ReservationLock) -> ReservationLockModel:
        return ReservationLockModel(
            id=lock.id,
            advertisement_id=lock.advertisement_id,
            renter_id=lock.renter_id,
            start_date=lock.period.start_date,
            end_date=lock.period.end_date,
            created_at=lock.created_at,
            expires_at=lock.expires_at,
            released_at=lock.released_at,
        )

    @staticmethod
    def to_domain(model: ReservationLockModel) -> ReservationLock:
        lock = ReservationLock.__new__(ReservationLock)

        lock._id = model.id
        lock._advertisement_id = model.advertisement_id
        lock._renter_id = model.renter_id
        lock._period = RentalPeriod(
            start_date=model.start_date,
            end_date=model.end_date,
        )
        lock._created_at = restore_utc(model.created_at)
        lock._expires_at = restore_utc(model.expires_at)
        lock._released_at = restore_utc(model.released_at)

        return lock
