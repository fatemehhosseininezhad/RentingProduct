from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.money import Money


@dataclass(frozen=True)
class AdvertisementData:
    id: UUID
    owner_id: UUID
    daily_price: Money
    max_rental_days: int
    is_available: bool