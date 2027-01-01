from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from rental_marketplace.refund.domain.aggregates.refund import Refund
from rental_marketplace.refund.domain.enums.refund_status import RefundStatus


class RefundResponse(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    id: UUID
    payment_id: UUID
    amount: int
    currency: str
    status: RefundStatus
    transaction_id: str | None
    attempt_count: int
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    @classmethod
    def from_refund(cls, refund: Refund) -> "RefundResponse":
        return cls(
            id=refund.id,
            payment_id=refund.payment_id,
            amount=refund.amount.amount,
            currency=refund.amount.currency,
            status=refund.status,
            transaction_id=refund.transaction_id,
            attempt_count=refund.attempt_count,
            created_at=refund.created_at,
            updated_at=refund.updated_at,
            completed_at=refund.completed_at,
        )
