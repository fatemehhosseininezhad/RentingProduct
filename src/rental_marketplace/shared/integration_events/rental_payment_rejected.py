from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.money import Money


@dataclass(frozen=True)
class RentalPaymentRejected:
    payment_id: UUID
    rental_id: UUID
    renter_id: UUID
    amount: Money
