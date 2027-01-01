from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.refund.application.use_cases.create_refund import CreateRefund
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_payment_rejected import RentalPaymentRejected


class RefundEventHandler:
    def __init__(self, payments: PaymentRepository, create_refund: CreateRefund):
        self.payments = payments
        self.create_refund = create_refund

    def handle(self, event: RentalDeliveryFailed | RentalPaymentRejected) -> None:
        if isinstance(event, RentalPaymentRejected):
            payment_id = event.payment_id
            operation_key = f"late-payment:{event.payment_id}"
        else:
            payment = self.payments.get_by_rental_id(event.rental_id)
            if payment is None:
                raise ValueError("Successful payment for rental was not found.")
            payment_id = payment.id
            operation_key = f"delivery-failure:{event.rental_id}"
        self.create_refund.execute(payment_id, operation_key)
