
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rental_marketplace.payment.application.ports.payment_repository import (
    PaymentRepository,
)
from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.infrastructure.persistence.sqlalchemy.mappers import (
    PaymentMapper,
)
from rental_marketplace.payment.infrastructure.persistence.sqlalchemy.models import (
    PaymentModel,
)


class SQLAlchemyPaymentRepository(PaymentRepository):

    def __init__(self, session: Session):
        self.session = session

    def add(self, payment: Payment) -> None:
        model = PaymentMapper.to_model(payment)

        try:
            self.session.add(model)
            self.session.flush()
        except IntegrityError as error:
            self.session.rollback()
            existing = self.get_by_rental_id(payment.rental_id)
            if existing is not None and existing.status != PaymentStatus.FAILED:
                raise ValueError("An active payment already exists for this rental.") from error
            raise
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, payment_id: UUID) -> Payment | None:
        statement = select(PaymentModel).where(
            PaymentModel.id == payment_id
        )

        model = self.session.execute(
            statement
        ).scalar_one_or_none()

        if model is None:
            return None

        return PaymentMapper.to_domain(model)

    def get_by_rental_id(self, rental_id: UUID) -> Payment | None:
        statement = (
            select(PaymentModel)
            .where(PaymentModel.rental_id == rental_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )

        model = self.session.execute(
            statement
        ).scalar_one_or_none()

        if model is None:
            return None

        return PaymentMapper.to_domain(model)

    def get_by_payer_id(self, payer_id: UUID, limit: int = 50, offset: int = 0) -> list[Payment]:
        statement = (
            select(PaymentModel)
            .where(PaymentModel.payer_id == payer_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [PaymentMapper.to_domain(model) for model in self.session.scalars(statement)]

    def update(self, payment: Payment) -> None:
        statement = select(PaymentModel).where(
            PaymentModel.id == payment.id
        )

        model = self.session.execute(
            statement
        ).scalar_one_or_none()

        if model is None:
            raise ValueError("Payment does not exist.")

        updated_model = PaymentMapper.to_model(payment)

        try:
            model.rental_id = updated_model.rental_id
            model.payer_id = updated_model.payer_id
            model.amount = updated_model.amount
            model.currency = updated_model.currency
            model.status = updated_model.status
            model.transaction_id = updated_model.transaction_id
            model.created_at = updated_model.created_at
            model.paid_at = updated_model.paid_at

            self.session.flush()

        except Exception:
            self.session.rollback()
            raise
