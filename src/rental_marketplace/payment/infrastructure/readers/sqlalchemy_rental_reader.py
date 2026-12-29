from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from rental_marketplace.payment.application.dto.rental_data import RentalData
from rental_marketplace.payment.application.ports.rental_reader import RentalReader
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import RentalModel
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc


class SQLAlchemyRentalReader(RentalReader):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, rental_id: UUID) -> RentalData | None:
        model = self.session.get(RentalModel, rental_id)
        if model is None:
            return None
        return RentalData(
            id=model.id,
            renter_id=model.renter_id,
            total_price=Money(model.total_price_amount, model.total_price_currency),
            owner_id=model.owner_id,
            is_payable=(
                model.status == "PENDING_PAYMENT"
                and restore_utc(model.expires_at) > datetime.now(timezone.utc)
            ),
        )
