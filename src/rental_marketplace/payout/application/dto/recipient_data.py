from dataclasses import dataclass
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.iban import IBAN


@dataclass(frozen=True)
class RecipientData:
    id: UUID
    iban: IBAN
