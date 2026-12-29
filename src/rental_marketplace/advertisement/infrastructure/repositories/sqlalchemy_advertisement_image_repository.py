from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from rental_marketplace.advertisement.application.dto.advertisement_image_data import (
    AdvertisementImageData,
)
from rental_marketplace.advertisement.application.ports.advertisement_image_repository import (
    AdvertisementImageRepository,
)
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.mappers import (
    AdvertisementImageMapper,
)
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import (
    AdvertisementImageModel,
)


class SQLAlchemyAdvertisementImageRepository(AdvertisementImageRepository):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, image_id: UUID) -> AdvertisementImageData | None:
        model = self.session.get(AdvertisementImageModel, image_id)
        return None if model is None else AdvertisementImageMapper.to_data(model)

    def get_for_advertisements(
        self, advertisement_ids: list[UUID]
    ) -> dict[UUID, list[AdvertisementImageData]]:
        if not advertisement_ids:
            return {}
        statement = (
            select(AdvertisementImageModel)
            .where(AdvertisementImageModel.advertisement_id.in_(advertisement_ids))
            .order_by(
                AdvertisementImageModel.advertisement_id,
                AdvertisementImageModel.position,
            )
        )
        images: dict[UUID, list[AdvertisementImageData]] = defaultdict(list)
        for model in self.session.scalars(statement):
            images[model.advertisement_id].append(AdvertisementImageMapper.to_data(model))
        return dict(images)

    def add_many(self, images: list[AdvertisementImageData]) -> None:
        self.session.add_all([AdvertisementImageMapper.to_model(image) for image in images])
        self.session.flush()

    def delete(self, image_id: UUID) -> None:
        model = self.session.get(AdvertisementImageModel, image_id)
        if model is None:
            raise LookupError("Advertisement image not found.")
        self.session.delete(model)
        self.session.flush()
