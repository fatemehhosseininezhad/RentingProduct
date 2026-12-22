
from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus


class Payout:
    def __init__(
        self,
        rental_id: UUID,
        owner_id: UUID,
        amount: Money,
    ):
        if not isinstance(rental_id, UUID):
            raise TypeError("Rental ID must be a UUID.")

        if not isinstance(owner_id, UUID):
            raise TypeError("Owner ID must be a UUID.")

        if not isinstance(amount, Money):
            raise TypeError("Amount must be a Money object.")



        self._id = uuid4()
        self._rental_id = rental_id
        self._owner_id = owner_id
        self._amount = amount
        self._status = PayoutStatus.PENDING
        self._transaction_id = None
        self._attempt_count = 0
        self._created_at = datetime.now(timezone.utc)
        self._completed_at = None

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def rental_id(self) -> UUID:
        return self._rental_id

    @property
    def owner_id(self) -> UUID:
        return self._owner_id

    @property
    def amount(self) -> Money:
        return self._amount

    @property
    def status(self) -> PayoutStatus:
        return self._status

    @property
    def transaction_id(self) -> str | None:
        return self._transaction_id

    @property
    def attempt_count(self) -> int:
        return self._attempt_count

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def completed_at(self) -> datetime | None:
        return self._completed_at

    def start_processing(self) -> None:
        if self._status not in (
            PayoutStatus.PENDING,
            PayoutStatus.FAILED,
        ):
            raise ValueError("Payout cannot be processed in its current state.")

        self._status = PayoutStatus.PROCESSING
        self._attempt_count += 1

    def mark_as_completed(self, transaction_id: str) -> None:
        if self._status != PayoutStatus.PROCESSING:
            raise ValueError("Only processing payouts can be completed.")

        if not isinstance(transaction_id, str) or not transaction_id.strip():
            raise ValueError("Transaction ID cannot be empty.")

        self._transaction_id = transaction_id.strip()
        self._status = PayoutStatus.COMPLETED
        self._completed_at = datetime.now(timezone.utc)

    def mark_as_failed(self) -> None:
        if self._status != PayoutStatus.PROCESSING:
            raise ValueError("Only processing payouts can be marked as failed.")

        self._status = PayoutStatus.FAILED
