from typing import Protocol
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class BankTransfer(Protocol):
    def transfer(self, idempotency_key: UUID, recipient_iban: IBAN, amount: Money) -> str:
        ...
