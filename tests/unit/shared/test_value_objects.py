from datetime import date, timedelta

import pytest

from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod


def test_address_strips_fields_and_rejects_invalid_values():
    address = Address(" Iran ", " Tehran ", " Valiasr ", " 123 ")
    assert (address.country, address.city, address.street, address.postal_code) == ("Iran", "Tehran", "Valiasr", "123")
    with pytest.raises(ValueError, match="city cannot be empty"):
        Address("Iran", " ", "Street", "123")
    with pytest.raises(TypeError, match="country must be a string"):
        Address(1, "Tehran", "Street", "123")


def test_email_normalizes_and_rejects_invalid_values():
    assert str(Email(" Person@Example.com ")) == "person@example.com"
    for value in ("", "@example.com", "person@", "person @example.com"):
        with pytest.raises(ValueError):
            Email(value)
    with pytest.raises(TypeError):
        Email(None)


def test_money_conversion_and_validation():
    assert Money(12, "IRT").to_rial() == Money(120, "IRR")
    assert Money(120, "IRR").to_toman() == Money(12, "IRT")
    assert Money(12, "IRR").to_rial() == Money(12, "IRR")
    assert Money(12, "IRT").to_toman() == Money(12, "IRT")
    with pytest.raises(ValueError, match="whole tomans"):
        Money(11, "IRR").to_toman()
    with pytest.raises(ValueError, match="negative"):
        Money(-1, "IRT")
    with pytest.raises(TypeError):
        Money(True, "IRT")
    with pytest.raises(ValueError, match="Currency"):
        Money(1, "USD")


def test_phone_number_normalizes_iran_country_code():
    assert PhoneNumber(" +989123456789 ").value == "09123456789"
    assert str(PhoneNumber("09123456789")) == "09123456789"
    with pytest.raises(ValueError):
        PhoneNumber("123")
    with pytest.raises(TypeError):
        PhoneNumber(9123456789)


def test_rental_period_duration_and_overlap_boundaries():
    first = RentalPeriod(date(2026, 1, 1), date(2026, 1, 4))
    overlapping = RentalPeriod(date(2026, 1, 3), date(2026, 1, 5))
    adjacent = RentalPeriod(date(2026, 1, 4), date(2026, 1, 6))
    assert first.duration_days == 3
    assert first.overlaps(overlapping)
    assert not first.overlaps(adjacent)
    with pytest.raises(ValueError, match="before end date"):
        RentalPeriod(date(2026, 1, 1), date(2026, 1, 1))
