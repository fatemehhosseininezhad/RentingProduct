import pytest

from rental_marketplace.identity.application.use_cases.register_user import RegisterUser
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber

class UserRepositoryFake:
    def __init__(self):
        self.added = []

    def add(self, user):
        self.added.append(user)

    def exists_by_phone_number(self, phone_number):
        return any(
            user.phone_number == phone_number
            for user in self.added
        )

    def exists_by_national_code(self, national_code):
        return any(
            user.national_code == national_code
            for user in self.added
        )


def test_register_user_persists_aggregate():
    repository = UserRepositoryFake()
    use_case = RegisterUser(repository)
    email = Email("ada@example.com")
    phone = PhoneNumber("09123456789")
    national_code = NationalCode("1234567891")
    address = Address("Iran", "Tehran", "Street", "123")

    user = use_case.execute("Ada", "Lovelace", email, phone, national_code,address)

    assert (user.first_name, user.last_name, user.email, user.phone_number,user.national_code, user.address) == ("Ada", "Lovelace", email, phone,national_code, address)
    assert repository.added == [user]


def test_invalid_user_is_not_persisted():
    repository = UserRepositoryFake()
    use_case = RegisterUser(repository)

    with pytest.raises(ValueError, match="First name cannot be empty"):
        use_case.execute(" ", "Lovelace", Email("ada@example.com"), PhoneNumber("09123456789"),NationalCode("123456789") ,Address("Iran", "Tehran", "Street", "123"))
    assert repository.added == []


def test_register_user_rejects_duplicate_phone_number():
    repository = UserRepositoryFake()
    use_case = RegisterUser(repository)

    email = Email("ada@example.com")
    phone = PhoneNumber("09123456789")
    national_code = NationalCode("1234567891")
    address = Address("Iran", "Tehran", "Street", "123")

    use_case.execute(
        "Ada", "Lovelace", email, phone, national_code, address
    )

    with pytest.raises(ValueError, match="Phone number is already registered"):
        use_case.execute(
            "Grace",
            "Hopper",
            Email("grace@example.com"),
            phone,
            NationalCode("1234567891"),
            address,
        )

    assert len(repository.added) == 1
