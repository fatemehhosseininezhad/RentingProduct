from uuid import UUID

from rental_marketplace.advertisement.application.ports.advertisement_repository import AdvertisementRepository
from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.shared.domain.value_objects.money import Money


class CreateAdvertisement:
    def __init__(
        self,
        advertisement_repository: AdvertisementRepository,
        policy: AdvertisementPolicy,
    ):
        self.advertisement_repository = advertisement_repository
        self.policy = policy

    def execute(
        self,
        owner_id: UUID,
        title: str,
        description: str,
        daily_price: Money,
        max_rental_days: int,
    ) -> Advertisement:
        advertisement = Advertisement(
            owner_id=owner_id,
            title=title,
            description=description,
            daily_price=daily_price,
            max_rental_days=max_rental_days,
            policy=self.policy,
        )
        self.advertisement_repository.add(advertisement)
        return advertisement
