from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.entities.advertisement_image import (
    AdvertisementImage,
)
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import (
    AdvertisementImageModel,
    AdvertisementModel,
)
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.shared.domain.value_objects.money import Money


class AdvertisementMapper:
    @staticmethod
    def to_model(advertisement: Advertisement) -> AdvertisementModel:
        return AdvertisementModel(
            id=advertisement.id,
            owner_id=advertisement.owner_id,
            title=advertisement.title,
            description=advertisement.description,
            daily_price_amount=advertisement.daily_price.amount,
            daily_price_currency=advertisement.daily_price.currency,
            max_rental_days=advertisement.max_rental_days,
            status=advertisement.status.value,
            created_at=advertisement.created_at,
            images=[AdvertisementImageMapper.to_model(image) for image in advertisement.images],
        )

    @staticmethod
    def to_domain(
        model: AdvertisementModel, policy: AdvertisementPolicy
    ) -> Advertisement:
        return Advertisement.reconstitute(
            advertisement_id=model.id,
            owner_id=model.owner_id,
            title=model.title,
            description=model.description,
            daily_price=Money(model.daily_price_amount, model.daily_price_currency),
            max_rental_days=model.max_rental_days,
            status=AdvertisementStatus(model.status),
            created_at=model.created_at,
            images=[AdvertisementImageMapper.to_domain(image) for image in model.images],
            policy=policy,
        )


class AdvertisementImageMapper:
    @staticmethod
    def to_model(image: AdvertisementImage) -> AdvertisementImageModel:
        return AdvertisementImageModel(
            id=image.id,
            advertisement_id=image.advertisement_id,
            file_path=image.storage_key,
            position=image.position,
            created_at=image.created_at,
        )

    @staticmethod
    def to_domain(model: AdvertisementImageModel) -> AdvertisementImage:
        return AdvertisementImage.reconstitute(
            image_id=model.id,
            advertisement_id=model.advertisement_id,
            storage_key=model.file_path,
            position=model.position,
            created_at=model.created_at,
        )
