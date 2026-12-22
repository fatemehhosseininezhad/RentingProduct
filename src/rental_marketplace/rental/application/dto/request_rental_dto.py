from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod


@dataclass(frozen=True)
class RequestRentalDTO:
    advertisement_id: UUID
    renter_id: UUID
    period: RentalPeriod
    pickup_address: Address
    return_address: Address