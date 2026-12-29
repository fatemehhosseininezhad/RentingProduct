from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.entities.advertisement_image import (
    AdvertisementImage,
)
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import (
    AdvertisementImageModel,
    AdvertisementModel,
)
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
    def to_domain(model: AdvertisementModel) -> Advertisement:
        advertisement = Advertisement.__new__(Advertisement)
        advertisement._id = model.id
        advertisement._owner_id = model.owner_id
        advertisement._title = model.title
        advertisement._description = model.description
        advertisement._daily_price = Money(model.daily_price_amount, model.daily_price_currency)
        advertisement._max_rental_days = model.max_rental_days
        advertisement._status = AdvertisementStatus(model.status)
        advertisement._created_at = model.created_at
        advertisement._restore_images(
            [AdvertisementImageMapper.to_domain(image) for image in model.images]
        )
        return advertisement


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
