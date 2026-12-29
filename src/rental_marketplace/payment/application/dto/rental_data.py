
from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.money import Money


@dataclass(frozen=True)
class RentalData:
    id: UUID
    renter_id: UUID
    total_price: Money
    is_payable: bool
    owner_id: UUID | None = None
