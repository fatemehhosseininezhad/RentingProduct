from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models import AdvertisementModel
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
        return advertisement
