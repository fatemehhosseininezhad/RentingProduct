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
            transaction_id=payment.transaction_id,
            created_at=payment.created_at,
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

        payment._status = PaymentStatus(model.status)
        payment._transaction_id = model.transaction_id
        payment._created_at = restore_utc(model.created_at)
        payment._paid_at = restore_utc(model.paid_at)

        return payment
