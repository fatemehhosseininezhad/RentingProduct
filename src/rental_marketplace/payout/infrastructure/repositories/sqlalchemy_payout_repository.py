from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.mappers import PayoutMapper
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.models import PayoutModel


class SQLAlchemyPayoutRepository(PayoutRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, payout: Payout) -> Payout:
        try:
            with self.session.begin_nested():
                self.session.add(PayoutMapper.to_model(payout))
                self.session.flush()
            return payout
        except IntegrityError:
            existing = self.get_by_rental_and_purpose(payout.rental_id, payout.purpose)
            if existing is not None:
                return existing
            raise
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, payout_id: UUID) -> Payout | None:
        model = self.session.get(PayoutModel, payout_id)
        return None if model is None else PayoutMapper.to_domain(model)

    def get_by_recipient_id(self, recipient_id: UUID, limit: int = 50, offset: int = 0) -> list[Payout]:
        statement = (
            select(PayoutModel)
            .where(PayoutModel.recipient_id == recipient_id)
            .order_by(PayoutModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [PayoutMapper.to_domain(model) for model in self.session.scalars(statement)]

    def get_by_rental_and_purpose(
        self,
        rental_id: UUID,
        purpose: PayoutPurpose,
    ) -> Payout | None:
        statement = select(PayoutModel).where(
            PayoutModel.rental_id == rental_id,
            PayoutModel.purpose == purpose.value,
        )
        model = self.session.execute(statement).scalar_one_or_none()
        return None if model is None else PayoutMapper.to_domain(model)

    def update(self, payout: Payout) -> None:
        try:
            model = self.session.get(PayoutModel, payout.id)
            if model is None:
                raise ValueError("Payout does not exist.")
            updated = PayoutMapper.to_model(payout)
            model.status = updated.status
            model.transaction_id = updated.transaction_id
            model.attempt_count = updated.attempt_count
            model.completed_at = updated.completed_at
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise

    def claim_for_processing(self, payout_id: UUID) -> Payout | None:
        try:
            statement = (
                select(PayoutModel)
                .where(PayoutModel.id == payout_id)
                .with_for_update()
            )
            model = self.session.execute(statement).scalar_one_or_none()
            if model is None:
                return None
            payout = PayoutMapper.to_domain(model)
            try:
                payout.start_processing()
            except ValueError:
                return None
            model.status = payout.status.value
            model.attempt_count = payout.attempt_count
            self.session.flush()
            return payout
        except Exception:
            self.session.rollback()
            raise
