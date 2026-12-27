
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from rental_marketplace.rental.application.ports.rental_repository import (
    RentalRepository,
)
from rental_marketplace.rental.domain.aggregates.rental import Rental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.mappers import (
    RentalMapper,
)
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import (
    RentalModel,
)
from rental_marketplace.shared.domain.value_objects.rental_period import (
    RentalPeriod,
)


class SQLAlchemyRentalRepository(RentalRepository):

    def __init__(self, session: Session):
        self.session = session

    def add(self, rental: Rental) -> None:
        model = RentalMapper.to_model(rental)

        try:
            self.session.add(model)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def has_conflicting_rental(
        self,
        advertisement_id: UUID,
        period: RentalPeriod,
        now: datetime,
    ) -> bool:

        active_statuses = [
            RentalStatus.CONFIRMED.value,
            RentalStatus.ACTIVE.value,
            RentalStatus.RETURN_PENDING.value,
        ]

        active_pending_payment = and_(
            RentalModel.status == RentalStatus.PENDING_PAYMENT.value,
            RentalModel.expires_at > now,
        )

        statement = select(RentalModel.id).where(
            RentalModel.advertisement_id == advertisement_id,

            RentalModel.start_date <= period.end_date,
            RentalModel.end_date >= period.start_date,

            or_(
                RentalModel.status.in_(active_statuses),
                active_pending_payment,
            ),
        ).limit(1)

        result = self.session.execute(statement).first()

        return result is not None
