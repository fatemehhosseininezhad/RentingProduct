from uuid import uuid4

import pytest

from rental_marketplace.advertisement.application.use_cases.create_advertisement import CreateAdvertisement
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.shared.domain.value_objects.money import Money


class AdvertisementRepositoryFake:
    def __init__(self):
        self.added = []

    def add(self, advertisement):
        self.added.append(advertisement)


def test_create_advertisement_persists_aggregate():
    repository = AdvertisementRepositoryFake()
    policy = AdvertisementPolicy(3)
    use_case = CreateAdvertisement(repository, policy)
    owner_id = uuid4()

    advertisement = use_case.execute(owner_id, " Camera ", " Film camera ", Money(300, "IRT"), 4)

    assert advertisement.owner_id == owner_id
    assert advertisement.title == "Camera"
    assert advertisement.description == "Film camera"
    assert advertisement.status is AdvertisementStatus.ACTIVE
    advertisement.ensure_image_capacity(3)
    with pytest.raises(ValueError, match="at most 3"):
        advertisement.ensure_image_capacity(4)
    assert repository.added == [advertisement]


def test_invalid_advertisement_is_not_persisted():
    repository = AdvertisementRepositoryFake()
    use_case = CreateAdvertisement(repository, AdvertisementPolicy(5))

    with pytest.raises(ValueError, match="Title cannot be empty"):
        use_case.execute(uuid4(), " ", "Description", Money(300, "IRT"), 4)
    assert repository.added == []
