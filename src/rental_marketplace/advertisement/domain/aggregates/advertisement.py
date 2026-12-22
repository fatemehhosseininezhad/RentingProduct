from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.advertisement.domain.enums.advertisement_status import (
    AdvertisementStatus,
)


class Advertisement:
    def __init__(
        self,
        owner_id: UUID,
        title: str,
        description: str,
        daily_price: Money,
        max_rental_days: int,
    ):
        self._validate_title(title)
        self._validate_description(description)
        self._validate_daily_price(daily_price)
        self._validate_max_rental_days(max_rental_days)
        self._id = uuid4()
        self._owner_id = owner_id
        self._title = title.strip()
        self._description = description.strip()
        self._daily_price = daily_price
        self._max_rental_days = max_rental_days
        self._status = AdvertisementStatus.ACTIVE
        self._created_at = datetime.now(timezone.utc)


    @property
    def id(self) -> UUID:
        return self._id

    @property
    def owner_id(self) -> UUID:
        return self._owner_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def description(self) -> str:
        return self._description

    @property
    def daily_price(self) -> Money:
        return self._daily_price

    @property
    def max_rental_days(self) -> int:
        return self._max_rental_days

    @property
    def status(self) -> AdvertisementStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at


    @staticmethod
    def _validate_title(title: str) -> None:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Title cannot be empty.")

    @staticmethod
    def _validate_description(description: str) -> None:
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Description cannot be empty.")

    @staticmethod
    def _validate_daily_price(daily_price: Money) -> None:
        if not isinstance(daily_price, Money):
            raise TypeError("Daily price must be a Money object.")

        if daily_price.amount <= 0:
            raise ValueError("Daily price must be positive.")

    @staticmethod
    def _validate_max_rental_days(max_rental_days: int) -> None:
        if (
            not isinstance(max_rental_days, int)
            or isinstance(max_rental_days, bool)
        ):
            raise TypeError("Maximum rental days must be an integer.")

        if max_rental_days <= 0:
            raise ValueError("Maximum rental days must be positive.")

    def change_price(self, new_price: Money) -> None:
        self._validate_daily_price(new_price)
        self._daily_price = new_price

    def change_max_rental_days(self, new_max_rental_days: int) -> None:
        self._validate_max_rental_days(new_max_rental_days)
        self._max_rental_days = new_max_rental_days

    def update_details(
        self,
        title: str,
        description: str,
    ) -> None:
        self._validate_title(title)
        self._validate_description(description)

        self._title = title.strip()
        self._description = description.strip()

    def make_unavailable(self) -> None:
        if self._status != AdvertisementStatus.ACTIVE:
            raise ValueError("Advertisement is not active.")

        self._status = AdvertisementStatus.UNAVAILABLE

    def make_available(self) -> None:
        if self._status != AdvertisementStatus.UNAVAILABLE:
            raise ValueError("Advertisement is not unavailable.")

        self._status = AdvertisementStatus.ACTIVE