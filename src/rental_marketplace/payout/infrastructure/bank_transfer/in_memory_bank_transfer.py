from threading import Lock
from uuid import UUID

from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class InMemoryBankTransfer:
    def __init__(self):
        self._transfers: dict[UUID, str] = {}
        self._lock = Lock()

    def transfer(self, idempotency_key: UUID, recipient_iban: IBAN, amount: Money) -> str:
        with self._lock:
            if idempotency_key not in self._transfers:
                self._transfers[idempotency_key] = f"local-{idempotency_key}"
            return self._transfers[idempotency_key]
