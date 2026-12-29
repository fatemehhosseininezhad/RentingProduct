from uuid import UUID, uuid4

import pytest

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
from rental_marketplace.advertisement.domain.entities.advertisement_image import AdvertisementImage
from rental_marketplace.advertisement.domain.enums.advertisement_status import AdvertisementStatus
from rental_marketplace.shared.domain.value_objects.money import Money


def create_advertisement():
    return Advertisement(uuid4(), " Bike ", " Good bike ", Money(100, "IRT"), 7)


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
        Advertisement(uuid4(), title, description, Money(100, "IRT"), 7)


def test_advertisement_validates_price_and_duration():
    with pytest.raises(TypeError, match="Money object"):
        Advertisement(uuid4(), "Bike", "Good", 1, 7)
    with pytest.raises(ValueError, match="positive"):
        Advertisement(uuid4(), "Bike", "Good", Money(0, "IRT"), 7)
    with pytest.raises(TypeError, match="integer"):
        Advertisement(uuid4(), "Bike", "Good", Money(1, "IRT"), True)
    with pytest.raises(ValueError, match="positive"):
        Advertisement(uuid4(), "Bike", "Good", Money(1, "IRT"), 0)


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
    ad = create_advertisement()
    images = [ad.add_image(f"{position}.png") for position in range(ad.MAX_IMAGES)]

    assert [image.position for image in ad.images] == list(range(ad.MAX_IMAGES))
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
