from dataclasses import dataclass

from rental_marketplace.payment.domain.aggregates.payment import Payment


@dataclass(frozen=True)
class PaymentInitiation:
    payment: Payment
    redirect_url: str | None
