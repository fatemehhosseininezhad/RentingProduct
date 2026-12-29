from uuid import UUID

from rental_marketplace.payment.application.exceptions import (
    PaymentNotFound,
    PaymentOwnershipRequired,
)
from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.application.ports.rental_reader import RentalReader
from rental_marketplace.payment.domain.aggregates.payment import Payment


class GetPayment:
    def __init__(self, repository: PaymentRepository, rental_reader: RentalReader):
        self.repository = repository
        self.rental_reader = rental_reader

    def execute(self, payment_id: UUID, user_id: UUID) -> Payment:
        payment = self.repository.get_by_id(payment_id)
        if payment is None:
            raise PaymentNotFound("Payment not found.")
        rental = self.rental_reader.get_by_id(payment.rental_id)
        if rental is None:
            raise PaymentNotFound("Payment not found.")
        if user_id != payment.payer_id and user_id != rental.owner_id:
            raise PaymentOwnershipRequired("Payment access is not allowed.")
        return payment
