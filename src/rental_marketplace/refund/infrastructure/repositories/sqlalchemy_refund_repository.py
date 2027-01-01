from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rental_marketplace.refund.application.ports.refund_repository import RefundRepository
from rental_marketplace.refund.domain.aggregates.refund import Refund
from rental_marketplace.refund.domain.enums.refund_status import RefundStatus
from rental_marketplace.refund.infrastructure.persistence.sqlalchemy.mappers import RefundMapper
from rental_marketplace.refund.infrastructure.persistence.sqlalchemy.models import RefundModel
from rental_marketplace.payment.infrastructure.persistence.sqlalchemy.models import PaymentModel


class SQLAlchemyRefundRepository(RefundRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, refund: Refund) -> Refund:
        try:
            self.session.add(RefundMapper.to_model(refund))
            self.session.flush()
            return refund
        except IntegrityError:
            self.session.rollback()
            existing = self.get_by_payment_id(refund.payment_id)
            if existing is not None:
                return existing
            raise

    def get_by_id(self, refund_id: UUID) -> Refund | None:
        model = self.session.get(RefundModel, refund_id)
        return None if model is None else RefundMapper.to_domain(model)

    def get_by_payment_id(self, payment_id: UUID) -> Refund | None:
        model = self.session.scalar(
            select(RefundModel).where(RefundModel.payment_id == payment_id)
        )
        return None if model is None else RefundMapper.to_domain(model)

    def get_by_idempotency_key(self, key: str) -> Refund | None:
        model = self.session.scalar(
            select(RefundModel).where(RefundModel.idempotency_key == key)
        )
        return None if model is None else RefundMapper.to_domain(model)

    def get_by_payer_id(self, payer_id: UUID, limit: int = 50, offset: int = 0) -> list[Refund]:
        statement = (
            select(RefundModel)
            .join(PaymentModel, PaymentModel.id == RefundModel.payment_id)
            .where(PaymentModel.payer_id == payer_id)
            .order_by(RefundModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [RefundMapper.to_domain(model) for model in self.session.scalars(statement)]

    def get_unknown(self, limit: int = 100) -> list[Refund]:
        statement = (
            select(RefundModel)
            .where(RefundModel.status.in_((RefundStatus.UNKNOWN.value, RefundStatus.PROCESSING.value)))
            .order_by(RefundModel.updated_at)
            .limit(limit)
        )
        return [RefundMapper.to_domain(model) for model in self.session.scalars(statement)]

    def update(self, refund: Refund) -> None:
        model = self.session.get(RefundModel, refund.id)
        if model is None:
            raise ValueError("Refund does not exist.")
        updated = RefundMapper.to_model(refund)
        model.status = updated.status
        model.gateway_reference = updated.gateway_reference
        model.transaction_id = updated.transaction_id
        model.attempt_count = updated.attempt_count
        model.updated_at = updated.updated_at
        model.completed_at = updated.completed_at
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()
