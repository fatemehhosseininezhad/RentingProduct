from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.shared.domain.value_objects.money import Money


class Payment:
    def __init__(self, rental_id: UUID, payer_id: UUID, amount: Money):
        if not isinstance(rental_id, UUID):
            raise TypeError("Rental ID must be a UUID.")
        if not isinstance(payer_id, UUID):
            raise TypeError("Payer ID must be a UUID.")
        if not isinstance(amount, Money):
            raise TypeError("Amount must be a Money object.")

        self._id = uuid4()
        self._rental_id = rental_id
        self._payer_id = payer_id
        self._amount = amount
        self._status = PaymentStatus.PENDING
        self._gateway_name: str | None = None
        self._gateway_authority: str | None = None
        self._idempotency_key = str(self._id)
        self._transaction_id: str | None = None
        self._created_at = datetime.now(timezone.utc)
        self._updated_at = self._created_at
        self._paid_at: datetime | None = None

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def rental_id(self) -> UUID:
        return self._rental_id

    @property
    def payer_id(self) -> UUID:
        return self._payer_id

    @property
    def amount(self) -> Money:
        return self._amount

    @property
    def status(self) -> PaymentStatus:
        return self._status

    @property
    def gateway_name(self) -> str | None:
        return self._gateway_name

    @property
    def gateway_authority(self) -> str | None:
        return self._gateway_authority

    @property
    def idempotency_key(self) -> str:
        return self._idempotency_key

    @property
    def transaction_id(self) -> str | None:
        return self._transaction_id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def paid_at(self) -> datetime | None:
        return self._paid_at

    def mark_processing(self, gateway_name: str, authority: str) -> None:
        if self._status not in (PaymentStatus.PENDING, PaymentStatus.UNKNOWN):
            raise ValueError("Only pending or unknown payments can be processed.")
        if not isinstance(gateway_name, str) or not gateway_name.strip():
            raise ValueError("Gateway name cannot be empty.")
        if not isinstance(authority, str) or not authority.strip():
            raise ValueError("Gateway authority cannot be empty.")
        if self._gateway_authority and self._gateway_authority != authority:
            raise ValueError("Payment already has a different gateway authority.")
        self._gateway_name = gateway_name.strip()
        self._gateway_authority = authority.strip()
        self._status = PaymentStatus.PROCESSING
        self._updated_at = datetime.now(timezone.utc)

    def mark_succeeded(self, transaction_id: str) -> None:
        if self._status is PaymentStatus.SUCCEEDED:
            if self._transaction_id == transaction_id:
                return
            raise ValueError("Payment already succeeded with another transaction.")
        if self._status not in (PaymentStatus.PROCESSING, PaymentStatus.UNKNOWN):
            raise ValueError("Only processing or unknown payments can succeed.")
        if not isinstance(transaction_id, str) or not transaction_id.strip():
            raise ValueError("Transaction ID cannot be empty.")
        self._transaction_id = transaction_id.strip()
        self._status = PaymentStatus.SUCCEEDED
        self._paid_at = datetime.now(timezone.utc)
        self._updated_at = self._paid_at

    def mark_failed(self) -> None:
        if self._status is PaymentStatus.SUCCEEDED:
            raise ValueError("Successful payment cannot become failed.")
        if self._status is PaymentStatus.FAILED:
            return
        self._status = PaymentStatus.FAILED
        self._updated_at = datetime.now(timezone.utc)

    def mark_unknown(self) -> None:
        if self._status is PaymentStatus.SUCCEEDED:
            raise ValueError("Successful payment cannot become unknown.")
        if self._status is PaymentStatus.FAILED:
            raise ValueError("Failed payment cannot become unknown.")
        self._status = PaymentStatus.UNKNOWN
        self._updated_at = datetime.now(timezone.utc)
