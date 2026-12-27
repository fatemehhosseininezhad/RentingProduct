
from uuid import UUID

from sqlalchemy import select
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
            self.session.commit()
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
