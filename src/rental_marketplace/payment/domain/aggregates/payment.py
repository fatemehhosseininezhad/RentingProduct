from datetime import datetime, timezone
from uuid import UUID, uuid4
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus


class Payment:
    def __init__(
        self,
        rental_id: UUID,
        payer_id: UUID,
        amount: Money,
    ):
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
        self._transaction_id = None
        self._created_at = datetime.now(timezone.utc)
        self._paid_at = None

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
    def transaction_id(self) -> str | None:
        return self._transaction_id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def paid_at(self) -> datetime | None:
        return self._paid_at

    def mark_as_paid(self, transaction_id: str) -> None:
        if self._status != PaymentStatus.PENDING:
            raise ValueError("Only pending payments can be marked as paid.")

        if not isinstance(transaction_id, str) or not transaction_id.strip():
            raise ValueError("Transaction ID cannot be empty.")

        self._transaction_id = transaction_id.strip()
        self._status = PaymentStatus.PAID
        self._paid_at = datetime.now(timezone.utc)

    def mark_as_failed(self) -> None:
        if self._status != PaymentStatus.PENDING:
            raise ValueError("Only pending payments can be marked as failed.")

        self._status = PaymentStatus.FAILED
