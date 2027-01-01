from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from rental_marketplace.rental.application.ports.reservation_lock_repository import (
    ReservationLockRepository,
)
from rental_marketplace.rental.domain.entities.reservation_lock import (
    ReservationLock,
)
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.mappers import (
    ReservationLockMapper,
)
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import (
    ReservationLockModel,
)

class SQLAlchemyReservationLockRepository(ReservationLockRepository):
    def __init__(self, session: Session):
        self.session = session

    def try_acquire(self, lock: ReservationLock) -> bool:
        try:
            if self.session.get_bind().dialect.name == "sqlite" and not self.session.in_transaction():
                self.session.connection(
                    execution_options={"sqlite_begin_mode": "IMMEDIATE"}
                )
            now = datetime.now(timezone.utc)
            statement = select(ReservationLockModel.id).where(
                ReservationLockModel.advertisement_id == lock.advertisement_id,
                ReservationLockModel.start_date < lock.period.end_date,
                ReservationLockModel.end_date > lock.period.start_date,
                ReservationLockModel.released_at.is_(None),
                ReservationLockModel.expires_at > now,
            ).limit(1)

            if self.session.execute(statement).first() is not None:
                return False

            self.session.add(ReservationLockMapper.to_model(lock))
            self.session.flush()
            return True
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, lock_id: UUID) -> ReservationLock | None:
        model = self.session.get(ReservationLockModel, lock_id)
        return None if model is None else ReservationLockMapper.to_domain(model)

    def save(self, lock: ReservationLock) -> None:
        try:
            model = self.session.get(ReservationLockModel, lock.id)
            if model is None:
                raise LookupError("Reservation lock not found.")
            model.released_at = lock.released_at
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise
