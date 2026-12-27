from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class PaymentSucceeded:
    payment_id: UUID
    rental_id: UUID
    payer_id: UUID