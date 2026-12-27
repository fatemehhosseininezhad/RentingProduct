from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.models import PayoutModel
from rental_marketplace.shared.domain.value_objects.money import Money


class PayoutMapper:

    @staticmethod
    def to_model(payout: Payout) -> PayoutModel:
        return PayoutModel(
            id=payout.id,
            rental_id=payout.rental_id,
            owner_id=payout.owner_id,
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
        payout._owner_id = model.owner_id

        payout._amount = Money(
            amount=model.amount,
            currency=model.currency,
        )

        payout._status = PayoutStatus(model.status)
        payout._transaction_id = model.transaction_id
        payout._attempt_count = model.attempt_count
        payout._created_at = model.created_at
        payout._completed_at = model.completed_at

        return payout