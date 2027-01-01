from rental_marketplace.refund.domain.aggregates.refund import Refund
from rental_marketplace.refund.domain.enums.refund_status import RefundStatus
from rental_marketplace.refund.infrastructure.persistence.sqlalchemy.models import RefundModel
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc


class RefundMapper:
    @staticmethod
    def to_model(refund: Refund) -> RefundModel:
        return RefundModel(
            id=refund.id,
            payment_id=refund.payment_id,
            amount=refund.amount.amount,
            currency=refund.amount.currency,
            idempotency_key=refund.idempotency_key,
            status=refund.status.value,
            gateway_reference=refund.gateway_reference,
            transaction_id=refund.transaction_id,
            attempt_count=refund.attempt_count,
            created_at=refund.created_at,
            updated_at=refund.updated_at,
            completed_at=refund.completed_at,
        )

    @staticmethod
    def to_domain(model: RefundModel) -> Refund:
        refund = Refund.__new__(Refund)
        refund._id = model.id
        refund._payment_id = model.payment_id
        refund._amount = Money(model.amount, model.currency)
        refund._idempotency_key = model.idempotency_key
        refund._status = RefundStatus(model.status)
        refund._gateway_reference = model.gateway_reference
        refund._transaction_id = model.transaction_id
        refund._attempt_count = model.attempt_count
        refund._created_at = restore_utc(model.created_at)
        refund._updated_at = restore_utc(model.updated_at)
        refund._completed_at = restore_utc(model.completed_at)
        return refund
