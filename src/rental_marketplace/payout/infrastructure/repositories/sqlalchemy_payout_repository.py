from sqlalchemy.orm import Session

from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.mappers import PayoutMapper


class SQLAlchemyPayoutRepository(PayoutRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, payout: Payout) -> None:
        try:
            self.session.add(PayoutMapper.to_model(payout))
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
