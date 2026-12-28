from typing import Protocol
from uuid import UUID

from rental_marketplace.payout.application.dto.recipient_data import RecipientData


class RecipientReader(Protocol):
    def get_by_id(self, recipient_id: UUID) -> RecipientData | None:
        ...
