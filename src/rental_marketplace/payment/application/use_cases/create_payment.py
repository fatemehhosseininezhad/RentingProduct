
from uuid import UUID

from rental_marketplace.payment.application.dto.rental_data import RentalData
from rental_marketplace.payment.application.exceptions import (
    PaymentAlreadyExists,
    PaymentNotAuthorized,
    RentalNotFound,
    RentalNotPayable,
)
from rental_marketplace.payment.application.ports.rental_reader import RentalReader
from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository
from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus


class CreatePayment:

    def __init__(
        self,
        rental_reader: RentalReader,
        payment_repository: PaymentRepository,
    ):
        self.rental_reader = rental_reader
        self.payment_repository = payment_repository

    def execute(
        self,
        rental_id: UUID,
        payer_id: UUID,
    ) -> Payment:

        if not isinstance(rental_id, UUID):
            raise TypeError("Rental ID must be a UUID.")

        if not isinstance(payer_id, UUID):
            raise TypeError("Payer ID must be a UUID.")

        rental: RentalData | None = self.rental_reader.get_by_id(
            rental_id
        )

        if rental is None:
            raise RentalNotFound("Rental not found.")


        if payer_id != rental.renter_id:
            raise PaymentNotAuthorized("Only the renter can pay for this rental.")


        if not rental.is_payable:
            raise RentalNotPayable("This rental is not payable.")


        existing_payment = self.payment_repository.get_by_rental_id(
            rental_id
        )

        if existing_payment is not None:
            if existing_payment.status == PaymentStatus.SUCCEEDED:
                raise PaymentAlreadyExists("This rental has already been paid.")

            if existing_payment.status != PaymentStatus.FAILED:
                raise PaymentAlreadyExists("A pending payment already exists.")


        payment = Payment(
            rental_id=rental.id,
            payer_id=payer_id,
            amount=rental.total_price,
        )

        self.payment_repository.add(payment)

        return payment
