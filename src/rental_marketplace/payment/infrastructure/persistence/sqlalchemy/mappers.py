from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.payment.infrastructure.persistence.sqlalchemy.models import PaymentModel
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc


class PaymentMapper:

    @staticmethod
    def to_model(payment: Payment) -> PaymentModel:
        return PaymentModel(
            id=payment.id,
            rental_id=payment.rental_id,
            payer_id=payment.payer_id,
            amount=payment.amount.amount,
            currency=payment.amount.currency,
            status=payment.status.value,
            gateway_name=payment.gateway_name,
            gateway_authority=payment.gateway_authority,
            idempotency_key=payment.idempotency_key,
            transaction_id=payment.transaction_id,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
            paid_at=payment.paid_at,
        )

    @staticmethod
    def to_domain(model: PaymentModel) -> Payment:
        payment = Payment.__new__(Payment)

        payment._id = model.id
        payment._rental_id = model.rental_id
        payment._payer_id = model.payer_id

        payment._amount = Money(
            amount=model.amount,
            currency=model.currency,
        )

        legacy_status = {"paid": PaymentStatus.SUCCEEDED.value}
        payment._status = PaymentStatus(legacy_status.get(model.status, model.status))
        payment._gateway_name = model.gateway_name
        payment._gateway_authority = model.gateway_authority
        payment._idempotency_key = model.idempotency_key or str(model.id)
        payment._transaction_id = model.transaction_id
        payment._created_at = restore_utc(model.created_at)
        payment._updated_at = restore_utc(model.updated_at or model.created_at)
        payment._paid_at = restore_utc(model.paid_at)

        return payment
