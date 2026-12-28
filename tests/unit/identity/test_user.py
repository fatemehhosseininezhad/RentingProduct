
import pytest

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.iban import IBAN


def create_user():
    return User(
        " Ada ",
        " Lovelace ",
        Email("ada@example.com"),
        PhoneNumber("09123456789"),
        NationalCode("1234567891"),
        Address("Iran", "Tehran", "Street", "123"),
        IBAN("IR840629600000001003242000"),
    )


def test_user_creation_and_profile_updates():
    user = create_user()

    assert (user.first_name, user.last_name, user.is_active) == (
        "Ada",
        "Lovelace",
        True,
    )

    address = Address("Iran", "Shiraz", "New Street", "456")
    phone = PhoneNumber("09987654321")

    user.update_profile(" Grace ", " Hopper ", phone, address)
    user.change_email(Email("grace@example.com"))

    assert (
        user.first_name,
        user.last_name,
        user.phone_number,
        user.address.city,
        user.email.value,
    ) == (
        "Grace",
        "Hopper",
        phone,
        "Shiraz",
        "grace@example.com",
    )


@pytest.mark.parametrize(
    "first,last",
    [("", "Lovelace"), ("Ada", " ")],
)
def test_user_rejects_empty_names(first, last):
    with pytest.raises(ValueError):
        User(
            first,
            last,
            Email("ada@example.com"),
            PhoneNumber("09123456789"),
            NationalCode("1234567891"),
            Address("Iran", "Tehran", "Street", "123"),
            IBAN("IR840629600000001003242000"),
        )


def test_user_validates_value_objects_and_activation():
    with pytest.raises(TypeError, match="Email object"):
        User(
            "Ada",
            "Lovelace",
            "ada@example.com",
            PhoneNumber("09123456789"),
            NationalCode("1234567891"),
            Address("Iran", "Tehran", "Street", "123"),
            IBAN("IR840629600000001003242000"),
        )

    user = create_user()

    user.deactivate()
    assert not user.is_active

    with pytest.raises(ValueError, match="already inactive"):
        user.deactivate()

    user.activate()

    with pytest.raises(ValueError, match="already active"):
        user.activate()
