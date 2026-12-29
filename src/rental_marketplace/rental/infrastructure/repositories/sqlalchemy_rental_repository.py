
from datetime import date, datetime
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
            self.session.flush()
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

            RentalModel.start_date < period.end_date,
            RentalModel.end_date > period.start_date,

            or_(
                RentalModel.status.in_(active_statuses),
                active_pending_payment,
            ),
        ).limit(1)

        result = self.session.execute(statement).first()

        return result is not None

    def get_by_id(self, rental_id: UUID) -> Rental | None:
        model = self.session.get(RentalModel, rental_id)

        if model is None:
            return None

        return RentalMapper.to_domain(model)

    def get_for_user(self, user_id: UUID, limit: int = 50, offset: int = 0) -> list[Rental]:
        statement = (
            select(RentalModel)
            .where(or_(RentalModel.renter_id == user_id, RentalModel.owner_id == user_id))
            .order_by(RentalModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [RentalMapper.to_domain(model) for model in self.session.scalars(statement)]

    def find_confirmed_overlapping(
        self,
        advertisement_id: UUID,
        start_date: date,
        end_date: date,
        exclude_rental_id: UUID,
    ) -> list[Rental]:
        if start_date >= end_date:
            return []
        statement = select(RentalModel).where(
            RentalModel.advertisement_id == advertisement_id,
            RentalModel.id != exclude_rental_id,
            RentalModel.status == RentalStatus.CONFIRMED.value,
            RentalModel.start_date < end_date,
            RentalModel.end_date > start_date,
        )
        return [RentalMapper.to_domain(model) for model in self.session.execute(statement).scalars()]

    def update(self, rental: Rental) -> None:
        try:
            model = self.session.get(RentalModel, rental.id)

            if model is None:
                raise LookupError(
                    f"Rental with id {rental.id} does not exist."
                )

            updated_model = RentalMapper.to_model(rental)

            model.status = updated_model.status
            model.payment_id = updated_model.payment_id
            model.picked_up_at = updated_model.picked_up_at
            model.return_requested_at = updated_model.return_requested_at
            model.delivery_failed_at = updated_model.delivery_failed_at
            model.returned_at = updated_model.returned_at
            model.cancelled_at = updated_model.cancelled_at

            self.session.flush()

        except Exception:
            self.session.rollback()
            raise
