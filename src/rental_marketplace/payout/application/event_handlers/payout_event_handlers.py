from rental_marketplace.payout.application.ports.recipient_reader import RecipientReader
from rental_marketplace.payout.application.use_cases.create_payout import CreatePayout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_payment_rejected import RentalPaymentRejected
from rental_marketplace.shared.integration_events.rental_receipt_confirmed import RentalReceiptConfirmed


class PayoutEventHandlers:
    def __init__(self, recipient_reader: RecipientReader, create_payout: CreatePayout):
        self.recipient_reader = recipient_reader
        self.create_payout = create_payout

    def owner_settlement(self, event: RentalReceiptConfirmed) -> None:
        recipient = self.recipient_reader.get_by_id(event.owner_id)
        if recipient is None:
            raise ValueError("Payout recipient not found.")
        self.create_payout.execute(
            event.rental_id,
            recipient.id,
            recipient.iban,
            event.amount,
            PayoutPurpose.OWNER_SETTLEMENT,
        )

    def renter_refund(self, event: RentalDeliveryFailed | RentalPaymentRejected) -> None:
        recipient = self.recipient_reader.get_by_id(event.renter_id)
        if recipient is None:
            raise ValueError("Payout recipient not found.")
        self.create_payout.execute(
            event.rental_id,
            recipient.id,
            recipient.iban,
            event.amount,
            PayoutPurpose.RENTER_REFUND,
        )
