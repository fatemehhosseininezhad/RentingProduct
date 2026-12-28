from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.application.exceptions import (
    NationalCodeAlreadyRegistered,
    PhoneNumberAlreadyRegistered,
)
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.domain.value_objects.iban import IBAN


class RegisterUser:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def execute(
        self,
        first_name: str,
        last_name: str,
        email: Email,
        phone_number: PhoneNumber,
        national_code: NationalCode,
        address: Address,
        iban: IBAN,
    ) -> User:

        if self.user_repository.exists_by_phone_number(phone_number):
            raise PhoneNumberAlreadyRegistered("Phone number is already registered.")

        if self.user_repository.exists_by_national_code(national_code):
            raise NationalCodeAlreadyRegistered("National code is already registered.")

        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone_number=phone_number,
            national_code=national_code,
            address=address,
            iban=iban,
        )

        self.user_repository.add(user)

        return user
