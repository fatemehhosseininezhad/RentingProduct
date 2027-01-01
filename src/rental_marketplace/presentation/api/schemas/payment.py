from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus


class PaymentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rental_id: UUID


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    id: UUID
    rental_id: UUID
    payer_id: UUID
    amount: int
    currency: str
    status: PaymentStatus
    transaction_id: str | None
    gateway_name: str | None = None
    gateway_authority: str | None = None
    redirect_url: str | None = None
    created_at: datetime
    paid_at: datetime | None

    @classmethod
    def from_payment(
        cls, payment: Payment, redirect_url: str | None = None
    ) -> "PaymentResponse":
        return cls(
            id=payment.id,
            rental_id=payment.rental_id,
            payer_id=payment.payer_id,
            amount=payment.amount.amount,
            currency=payment.amount.currency,
            status=payment.status,
            transaction_id=payment.transaction_id,
            gateway_name=payment.gateway_name,
            gateway_authority=payment.gateway_authority,
            redirect_url=redirect_url,
            created_at=payment.created_at,
            paid_at=payment.paid_at,
        )
