from rental_marketplace.payment.application.dto.gateway_result import (
    GatewayTimeout,
    GatewayUnavailable,
    PaymentRequestStatus,
)
from rental_marketplace.payment.application.dto.payment_initiation import PaymentInitiation
from rental_marketplace.payment.application.ports.payment_gateway import PaymentGateway
from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.application.use_cases.create_payment import CreatePayment


class InitiatePayment:
    def __init__(
        self,
        create_payment: CreatePayment,
        repository: PaymentRepository,
        gateway: PaymentGateway,
        callback_url: str,
    ):
        self.create_payment = create_payment
        self.repository = repository
        self.gateway = gateway
        self.callback_url = callback_url

    def execute(self, rental_id, payer_id) -> PaymentInitiation:
        payment = self.create_payment.execute(rental_id, payer_id)
        self.repository.commit()
        try:
            result = self.gateway.request_payment(
                str(payment.id),
                payment.amount.amount,
                payment.amount.currency,
                payment.idempotency_key,
                self.callback_url,
            )
        except (GatewayTimeout, GatewayUnavailable):
            payment.mark_unknown()
            self.repository.update(payment)
            self.repository.commit()
            return PaymentInitiation(payment, None)

        if result.status is PaymentRequestStatus.FAILED:
            payment.mark_failed()
            redirect_url = None
        elif result.status is PaymentRequestStatus.UNKNOWN or not result.authority:
            payment.mark_unknown()
            redirect_url = None
        else:
            payment.mark_processing(self.gateway.name, result.authority)
            redirect_url = result.redirect_url
        self.repository.update(payment)
        self.repository.commit()
        return PaymentInitiation(payment, redirect_url)
