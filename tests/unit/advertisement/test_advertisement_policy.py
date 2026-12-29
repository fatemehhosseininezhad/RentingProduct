import pytest

from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy


@pytest.mark.parametrize("max_images", [0, -1])
def test_advertisement_policy_requires_positive_max_images(max_images):
    with pytest.raises(ValueError, match="must be positive"):
        AdvertisementPolicy(max_images)


@pytest.mark.parametrize("max_images", [True, 1.5, "5"])
def test_advertisement_policy_requires_integer_max_images(max_images):
    with pytest.raises(TypeError, match="must be an integer"):
        AdvertisementPolicy(max_images)
