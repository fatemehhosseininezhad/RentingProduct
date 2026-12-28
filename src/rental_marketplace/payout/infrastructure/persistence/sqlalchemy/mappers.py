from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.models import PayoutModel
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc


class PayoutMapper:

    @staticmethod
    def to_model(payout: Payout) -> PayoutModel:
        return PayoutModel(
            id=payout.id,
            rental_id=payout.rental_id,
            recipient_id=payout.recipient_id,
            recipient_iban=payout.recipient_iban.value,
            purpose=payout.purpose.value,
            amount=payout.amount.amount,
            currency=payout.amount.currency,
            status=payout.status.value,
            transaction_id=payout.transaction_id,
            attempt_count=payout.attempt_count,
            created_at=payout.created_at,
            completed_at=payout.completed_at,
        )

    @staticmethod
    def to_domain(model: PayoutModel) -> Payout:
        payout = Payout.__new__(Payout)

        payout._id = model.id
        payout._rental_id = model.rental_id
        payout._recipient_id = model.recipient_id
        payout._recipient_iban = IBAN(model.recipient_iban)
        payout._purpose = PayoutPurpose(model.purpose)

        payout._amount = Money(
            amount=model.amount,
            currency=model.currency,
        )

        payout._status = PayoutStatus(model.status)
        payout._transaction_id = model.transaction_id
        payout._attempt_count = model.attempt_count
        payout._created_at = restore_utc(model.created_at)
        payout._completed_at = restore_utc(model.completed_at)

        return payout
