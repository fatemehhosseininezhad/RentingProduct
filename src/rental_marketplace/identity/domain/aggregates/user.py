
from datetime import datetime, timezone
from uuid import UUID, uuid4

from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.iban import IBAN


class User:
    def __init__(
        self,
        first_name: str,
        last_name: str,
        email: Email,
        phone_number: PhoneNumber,
        national_code: NationalCode,
        address: Address,
        iban: IBAN,
    ):
        self._validate_name(first_name, "First name")
        self._validate_name(last_name, "Last name")

        if not isinstance(email, Email):
            raise TypeError("Email must be an Email object.")

        if not isinstance(phone_number, PhoneNumber):
            raise TypeError("Phone number must be a PhoneNumber object.")

        if not isinstance(address, Address):
            raise TypeError("Address must be an Address object.")

        if not isinstance(national_code, NationalCode):
            raise TypeError("National code must be a NationalCode object.")

        if not isinstance(iban, IBAN):
            raise TypeError("IBAN must be an IBAN object.")

        self._id = uuid4()
        self._first_name = first_name.strip()
        self._last_name = last_name.strip()
        self._email = email
        self._phone_number = phone_number
        self._national_code = national_code
        self._address = address
        self._iban = iban
        self._is_active = True
        self._created_at = datetime.now(timezone.utc)

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def first_name(self) -> str:
        return self._first_name

    @property
    def last_name(self) -> str:
        return self._last_name

    @property
    def email(self) -> Email:
        return self._email

    @property
    def phone_number(self) -> PhoneNumber:
        return self._phone_number

    @property
    def national_code(self) -> NationalCode:
        return self._national_code

    @property
    def address(self) -> Address:
        return self._address

    @property
    def iban(self) -> IBAN:
        return self._iban

    @property
    def is_active(self) -> bool:
        return self._is_active

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @staticmethod
    def _validate_name(value: str, field_name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} cannot be empty.")

    def update_profile(
        self,
        first_name: str,
        last_name: str,
        phone_number: PhoneNumber,
        address: Address,
    ) -> None:
        self._validate_name(first_name, "First name")
        self._validate_name(last_name, "Last name")

        if not isinstance(phone_number, PhoneNumber):
            raise TypeError("Phone number must be a PhoneNumber object.")

        if not isinstance(address, Address):
            raise TypeError("Address must be an Address object.")

        self._first_name = first_name.strip()
        self._last_name = last_name.strip()
        self._phone_number = phone_number
        self._address = address

    def change_email(self, new_email: Email) -> None:
        if not isinstance(new_email, Email):
            raise TypeError("Email must be an Email object.")

        self._email = new_email

    def deactivate(self) -> None:
        if not self._is_active:
            raise ValueError("User is already inactive.")

        self._is_active = False

    def activate(self) -> None:
        if self._is_active:
            raise ValueError("User is already active.")

        self._is_active = True
