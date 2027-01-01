from threading import Lock
from uuid import UUID

from rental_marketplace.payout.application.dto.transfer_result import (
    TransferResult,
    TransferStatus,
    TransferTimeout,
)
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class FakeBankTransfer:
    name = "fake"

    def __init__(self):
        self.outcome = TransferStatus.SUCCEEDED
        self.timeout = False
        self._transfers: dict[UUID, TransferResult] = {}
        self._lock = Lock()

    def transfer(
        self, idempotency_key: UUID, recipient_iban: IBAN, amount: Money
    ) -> TransferResult:
        with self._lock:
            existing = self._transfers.get(idempotency_key)
            if existing is not None:
                return existing
            transaction_id = (
                f"local-{idempotency_key}"
                if self.outcome is TransferStatus.SUCCEEDED else None
            )
            result = TransferResult(self.outcome, transaction_id)
            if result.status is not TransferStatus.FAILED:
                self._transfers[idempotency_key] = result
            if self.timeout:
                raise TransferTimeout("Fake transfer outcome is unknown.")
            return result

    def get_status(self, idempotency_key: UUID) -> TransferResult:
        return self._transfers.get(
            idempotency_key, TransferResult(TransferStatus.UNKNOWN)
        )
