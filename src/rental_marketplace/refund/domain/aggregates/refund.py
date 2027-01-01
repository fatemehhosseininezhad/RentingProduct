from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.refund.domain.enums.refund_status import RefundStatus
from rental_marketplace.shared.domain.value_objects.money import Money


class Refund:
    def __init__(self, payment_id: UUID, amount: Money, idempotency_key: str):
        if not isinstance(payment_id, UUID):
            raise TypeError("Payment ID must be a UUID.")
        if not isinstance(amount, Money):
            raise TypeError("Refund amount must be Money.")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("Refund idempotency key cannot be empty.")
        self._id = uuid4()
        self._payment_id = payment_id
        self._amount = amount
        self._idempotency_key = idempotency_key.strip()
        self._status = RefundStatus.PENDING
        self._gateway_reference: str | None = None
        self._transaction_id: str | None = None
        self._attempt_count = 0
        self._created_at = datetime.now(timezone.utc)
        self._updated_at = self._created_at
        self._completed_at: datetime | None = None

    @property
    def id(self) -> UUID: return self._id
    @property
    def payment_id(self) -> UUID: return self._payment_id
    @property
    def amount(self) -> Money: return self._amount
    @property
    def idempotency_key(self) -> str: return self._idempotency_key
    @property
    def status(self) -> RefundStatus: return self._status
    @property
    def gateway_reference(self) -> str | None: return self._gateway_reference
    @property
    def transaction_id(self) -> str | None: return self._transaction_id
    @property
    def attempt_count(self) -> int: return self._attempt_count
    @property
    def created_at(self) -> datetime: return self._created_at
    @property
    def updated_at(self) -> datetime: return self._updated_at
    @property
    def completed_at(self) -> datetime | None: return self._completed_at

    def start_processing(self, gateway_reference: str | None = None) -> None:
        if self._status is not RefundStatus.PENDING:
            raise ValueError("Only pending refunds can be processed.")
        self._status = RefundStatus.PROCESSING
        self._gateway_reference = gateway_reference
        self._attempt_count += 1
        self._updated_at = datetime.now(timezone.utc)

    def mark_succeeded(self, transaction_id: str) -> None:
        if self._status not in (RefundStatus.PROCESSING, RefundStatus.UNKNOWN):
            raise ValueError("Only processing or unknown refunds can succeed.")
        if not isinstance(transaction_id, str) or not transaction_id.strip():
            raise ValueError("Refund transaction ID cannot be empty.")
        self._status = RefundStatus.SUCCEEDED
        self._transaction_id = transaction_id.strip()
        self._completed_at = datetime.now(timezone.utc)
        self._updated_at = self._completed_at

    def mark_failed(self) -> None:
        if self._status is RefundStatus.SUCCEEDED:
            raise ValueError("Successful refund cannot become failed.")
        self._status = RefundStatus.FAILED
        self._updated_at = datetime.now(timezone.utc)

    def set_gateway_reference(self, reference: str | None) -> None:
        if self._status is not RefundStatus.PROCESSING:
            raise ValueError("Gateway reference requires processing refund.")
        self._gateway_reference = reference

    def mark_unknown(self) -> None:
        if self._status in (RefundStatus.SUCCEEDED, RefundStatus.FAILED):
            raise ValueError("Final refund cannot become unknown.")
        self._status = RefundStatus.UNKNOWN
        self._updated_at = datetime.now(timezone.utc)
