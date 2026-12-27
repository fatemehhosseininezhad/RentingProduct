from rental_marketplace.rental.application.ports.rental_repository import (
    RentalRepository,
)
from rental_marketplace.shared.integration_events.payment_succeeded import (
    PaymentSucceeded,
)


class PaymentSucceededHandler:
    def __init__(self, rental_repository: RentalRepository):
        self.rental_repository = rental_repository

    def handle(self, event: PaymentSucceeded) -> None:
        rental = self.rental_repository.get_by_id(event.rental_id)

        if rental is None:
            raise ValueError("Rental not found.")

        if rental.renter_id != event.payer_id:
            raise ValueError("Payment payer does not match rental renter.")

        rental.confirm_payment()

        self.rental_repository.update(rental)