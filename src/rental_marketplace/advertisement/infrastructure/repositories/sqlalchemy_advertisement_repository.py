from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.mappers import AdvertisementMapper
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import AdvertisementModel


class SQLAlchemyAdvertisementRepository(AdvertisementRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, advertisement: Advertisement) -> None:
        try:
            self.session.add(AdvertisementMapper.to_model(advertisement))
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, advertisement_id: UUID) -> Advertisement | None:
        model = self.session.get(AdvertisementModel, advertisement_id)
        return None if model is None else AdvertisementMapper.to_domain(model)

    def get_active(self, title: str | None = None) -> list[Advertisement]:
        statement = (
            select(AdvertisementModel)
            .where(AdvertisementModel.status == AdvertisementStatus.ACTIVE.value)
        )
        title = title.strip() if title is not None else ""
        if title:
            escaped_title = (
                title.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            statement = statement.where(
                AdvertisementModel.title.ilike(f"%{escaped_title}%", escape="\\")
            )
        statement = statement.order_by(AdvertisementModel.created_at.desc())
        return [AdvertisementMapper.to_domain(model) for model in self.session.scalars(statement)]

    def get_by_owner_id(self, owner_id: UUID) -> list[Advertisement]:
        statement = (
            select(AdvertisementModel)
            .where(AdvertisementModel.owner_id == owner_id)
            .order_by(AdvertisementModel.created_at.desc())
        )
        return [AdvertisementMapper.to_domain(model) for model in self.session.scalars(statement)]

    def update(self, advertisement: Advertisement) -> None:
        try:
            model = self.session.get(AdvertisementModel, advertisement.id)
            if model is None:
                raise LookupError("Advertisement not found.")
            updated = AdvertisementMapper.to_model(advertisement)
            model.title = updated.title
            model.description = updated.description
            model.daily_price_amount = updated.daily_price_amount
            model.daily_price_currency = updated.daily_price_currency
            model.max_rental_days = updated.max_rental_days
            model.status = updated.status
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise
