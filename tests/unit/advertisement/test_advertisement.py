from uuid import uuid4

import pytest

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement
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
