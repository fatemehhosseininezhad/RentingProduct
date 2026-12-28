from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.money import Money


@dataclass(frozen=True)
class RentalReceiptConfirmed:
    rental_id: UUID
    owner_id: UUID
    amount: Money
