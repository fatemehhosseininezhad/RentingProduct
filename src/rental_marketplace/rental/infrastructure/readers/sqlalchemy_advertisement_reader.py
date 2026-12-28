from uuid import UUID

from sqlalchemy.orm import Session

from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import AdvertisementModel
from rental_marketplace.rental.application.dto.advertisement_data import AdvertisementData
from rental_marketplace.rental.application.ports.advertisement_reader import AdvertisementReader
from rental_marketplace.shared.domain.value_objects.money import Money


class SQLAlchemyAdvertisementReader(AdvertisementReader):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, advertisement_id: UUID) -> AdvertisementData | None:
        model = self.session.get(AdvertisementModel, advertisement_id)
        if model is None:
            return None
        return AdvertisementData(
            id=model.id,
            owner_id=model.owner_id,
            daily_price=Money(model.daily_price_amount, model.daily_price_currency),
            max_rental_days=model.max_rental_days,
            is_available=model.status == "active",
        )
