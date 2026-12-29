from uuid import UUID, uuid4

import pytest

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.entities.advertisement_image import AdvertisementImage
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.shared.domain.value_objects.money import Money


def create_advertisement(policy=None):
    policy = policy or AdvertisementPolicy(5)
    return Advertisement(uuid4(), " Bike ", " Good bike ", Money(100, "IRT"), 7, policy)


def test_create_and_update_advertisement():
    ad = create_advertisement()
    assert ad.title == "Bike" and ad.description == "Good bike"
    assert ad.status is AdvertisementStatus.ACTIVE
    ad.change_price(Money(200, "IRT"))
    ad.change_max_rental_days(10)
    ad.update_details(" Scooter ", " Fast ")
    assert (ad.daily_price.amount, ad.max_rental_days, ad.title, ad.description) == (200, 10, "Scooter", "Fast")


@pytest.mark.parametrize("title,description", [("", "valid"), ("valid", " ")])
def test_advertisement_rejects_empty_details(title, description):
    with pytest.raises(ValueError):
        Advertisement(uuid4(), title, description, Money(100, "IRT"), 7, AdvertisementPolicy(5))


def test_advertisement_validates_price_and_duration():
    with pytest.raises(TypeError, match="Money object"):
        Advertisement(uuid4(), "Bike", "Good", 1, 7, AdvertisementPolicy(5))
    with pytest.raises(ValueError, match="positive"):
        Advertisement(uuid4(), "Bike", "Good", Money(0, "IRT"), 7, AdvertisementPolicy(5))
    with pytest.raises(TypeError, match="integer"):
        Advertisement(uuid4(), "Bike", "Good", Money(1, "IRT"), True, AdvertisementPolicy(5))
    with pytest.raises(ValueError, match="positive"):
        Advertisement(uuid4(), "Bike", "Good", Money(1, "IRT"), 0, AdvertisementPolicy(5))


def test_advertisement_availability_transitions():
    ad = create_advertisement()
    with pytest.raises(ValueError, match="not unavailable"):
        ad.make_available()
    ad.make_unavailable()
    assert ad.status is AdvertisementStatus.UNAVAILABLE
    with pytest.raises(ValueError, match="not active"):
        ad.make_unavailable()
    ad.make_available()
    assert ad.status is AdvertisementStatus.ACTIVE


def test_advertisement_owns_images_and_maintains_positions_and_limit():
    policy = AdvertisementPolicy(5)
    ad = create_advertisement(policy)
    images = [ad.add_image(f"{position}.png") for position in range(policy.max_images)]

    assert [image.position for image in ad.images] == list(range(policy.max_images))
    assert all(image.advertisement_id == ad.id for image in ad.images)
    assert all(isinstance(image.id, UUID) for image in ad.images)
    assert all(image.created_at.tzinfo is not None for image in ad.images)
    with pytest.raises(ValueError, match="at most 5"):
        ad.add_image("extra.png")

    ad.remove_image(images[1].id)

    assert [image.position for image in ad.images] == [0, 1, 2, 3]
    with pytest.raises(ValueError, match="not found"):
        ad.remove_image(images[1].id)


@pytest.mark.parametrize("position", [-1, True])
def test_advertisement_image_rejects_invalid_position(position):
    ad = create_advertisement()
    expected_error = TypeError if isinstance(position, bool) else ValueError

    with pytest.raises(expected_error):
        AdvertisementImage(ad.id, "image.png", position)


def test_different_policies_enforce_different_advertisement_image_limits():
    two_image_policy = AdvertisementPolicy(2)
    four_image_policy = AdvertisementPolicy(4)
    two_image_ad = create_advertisement(two_image_policy)
    four_image_ad = create_advertisement(four_image_policy)

    two_image_ad.ensure_image_capacity(2)
    four_image_ad.ensure_image_capacity(4)
    with pytest.raises(ValueError, match="at most 2"):
        two_image_ad.ensure_image_capacity(3)
    with pytest.raises(ValueError, match="at most 4"):
        four_image_ad.ensure_image_capacity(5)


def test_reconstitution_uses_injected_policy_for_image_count():
    source = create_advertisement(AdvertisementPolicy(3))
    images = [source.add_image(f"{index}.png") for index in range(3)]

    restored = Advertisement.reconstitute(
        advertisement_id=source.id,
        owner_id=source.owner_id,
        title=source.title,
        description=source.description,
        daily_price=source.daily_price,
        max_rental_days=source.max_rental_days,
        status=source.status,
        created_at=source.created_at,
        images=list(images),
        policy=AdvertisementPolicy(3),
    )

    assert len(restored.images) == 3
    with pytest.raises(ValueError, match="at most 2"):
        Advertisement.reconstitute(
            advertisement_id=source.id,
            owner_id=source.owner_id,
            title=source.title,
            description=source.description,
            daily_price=source.daily_price,
            max_rental_days=source.max_rental_days,
            status=source.status,
            created_at=source.created_at,
            images=list(images),
            policy=AdvertisementPolicy(2),
        )
