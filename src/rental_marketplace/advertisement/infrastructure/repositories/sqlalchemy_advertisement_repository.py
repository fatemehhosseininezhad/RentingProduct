from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.mappers import (
    AdvertisementImageMapper,
    AdvertisementMapper,
)
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import AdvertisementModel
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy


class SQLAlchemyAdvertisementRepository(AdvertisementRepository):
    def __init__(self, session: Session, policy: AdvertisementPolicy):
        self.session = session
        self.policy = policy

    def add(self, advertisement: Advertisement) -> None:
        try:
            self.session.add(AdvertisementMapper.to_model(advertisement))
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, advertisement_id: UUID) -> Advertisement | None:
        model = self.session.get(AdvertisementModel, advertisement_id)
        return None if model is None else AdvertisementMapper.to_domain(model, self.policy)

    def get_active(
        self, title: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        statement = (
            select(AdvertisementModel)
            .options(selectinload(AdvertisementModel.images))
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
        statement = (
            statement.order_by(AdvertisementModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [
            AdvertisementMapper.to_domain(model, self.policy)
            for model in self.session.scalars(statement)
        ]

    def get_by_owner_id(
        self, owner_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Advertisement]:
        statement = (
            select(AdvertisementModel)
            .options(selectinload(AdvertisementModel.images))
            .where(AdvertisementModel.owner_id == owner_id)
            .order_by(AdvertisementModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [
            AdvertisementMapper.to_domain(model, self.policy)
            for model in self.session.scalars(statement)
        ]

    def update(self, advertisement: Advertisement) -> None:
        try:
            model = self.session.get(AdvertisementModel, advertisement.id)
            if model is None:
                raise LookupError("Advertisement not found.")
            model.title = advertisement.title
            model.description = advertisement.description
            model.daily_price_amount = advertisement.daily_price.amount
            model.daily_price_currency = advertisement.daily_price.currency
            model.max_rental_days = advertisement.max_rental_days
            model.status = advertisement.status.value
            image_models = {image.id: image for image in model.images}
            image_ids = {image.id for image in advertisement.images}
            for image_model in list(model.images):
                if image_model.id not in image_ids:
                    model.images.remove(image_model)
            for position, image_model in enumerate(
                model.images, start=self.policy.max_images
            ):
                image_model.position = position
            self.session.flush()
            for image in advertisement.images:
                image_model = image_models.get(image.id)
                if image_model is None:
                    model.images.append(AdvertisementImageMapper.to_model(image))
                else:
                    image_model.file_path = image.storage_key
                    image_model.position = image.position
                    image_model.created_at = image.created_at
            self.session.flush()
        except Exception:
            self.session.rollback()
            raise
