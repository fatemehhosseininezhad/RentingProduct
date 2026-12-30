from typing import Protocol
from uuid import UUID

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.identity.application.dto.user_credentials import UserCredentials
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber


class UserRepository(Protocol):
    def add(self, user: User, password_hash: str) -> None:
        ...

    def exists_by_email(self, email: Email) -> bool:
        ...

    def get_credentials_by_email(self, email: Email) -> UserCredentials | None:
        ...

    def exists_by_phone_number(self, phone_number: PhoneNumber) -> bool:
        ...

    def exists_by_national_code(self, national_code: NationalCode) -> bool:
        ...

    def exists_by_iban(self, iban: IBAN) -> bool:
        ...

    def get_by_id(self, user_id: UUID) -> User | None:
        ...
