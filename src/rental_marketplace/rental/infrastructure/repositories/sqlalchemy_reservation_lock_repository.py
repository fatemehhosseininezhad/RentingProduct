from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import and_, select, text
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
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.session import (
    SessionFactory,
)


class SQLAlchemyReservationLockRepository(ReservationLockRepository):

    def try_acquire(self, lock: ReservationLock) -> bool:
        with SessionFactory() as session:
            try:

                session.execute(text("BEGIN IMMEDIATE"))

                now = datetime.now(timezone.utc)

                statement = select(ReservationLockModel.id).where(
                    ReservationLockModel.advertisement_id
                    == lock.advertisement_id,

                    ReservationLockModel.start_date < lock.period.end_date,
                    ReservationLockModel.end_date > lock.period.start_date,

                    ReservationLockModel.released_at.is_(None),
                    ReservationLockModel.expires_at > now,
                ).limit(1)

                conflict = session.execute(statement).first()

                if conflict is not None:
                    session.rollback()
                    return False

                model = ReservationLockMapper.to_model(lock)

                session.add(model)
                session.commit()

                return True

            except Exception:
                session.rollback()
                raise

    def get_by_id(self, lock_id: UUID) -> ReservationLock | None:
        with SessionFactory() as session:
            model = session.get(ReservationLockModel, lock_id)

            if model is None:
                return None

            return ReservationLockMapper.to_domain(model)

    def save(self, lock: ReservationLock) -> None:
        with SessionFactory() as session:
            try:
                model = session.get(ReservationLockModel, lock.id)

                if model is None:
                    raise LookupError("Reservation lock not found.")

                model.released_at = lock.released_at

                session.commit()

            except Exception:
                session.rollback()
                raise