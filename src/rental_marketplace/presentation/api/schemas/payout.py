from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus


class PayoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    id: UUID
    rental_id: UUID
    recipient_id: UUID
    amount: int
    currency: str
    purpose: PayoutPurpose
    status: PayoutStatus
    transaction_id: str | None
    attempt_count: int
    created_at: datetime
    completed_at: datetime | None

    @classmethod
    def from_payout(cls, payout: Payout) -> "PayoutResponse":
        return cls(
            id=payout.id,
            rental_id=payout.rental_id,
            recipient_id=payout.recipient_id,
            amount=payout.amount.amount,
            currency=payout.amount.currency,
            purpose=payout.purpose,
            status=payout.status,
            transaction_id=payout.transaction_id,
            attempt_count=payout.attempt_count,
            created_at=payout.created_at,
            completed_at=payout.completed_at,
        )
