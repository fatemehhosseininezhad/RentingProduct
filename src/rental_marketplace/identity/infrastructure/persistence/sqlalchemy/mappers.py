from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models import UserModel
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.datetime_utils import restore_utc


class UserMapper:
    @staticmethod
    def to_model(user: User) -> UserModel:
        return UserModel(
            id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email.value,
            phone_number=user.phone_number.value,
            national_code=user.national_code.value,
            country=user.address.country,
            city=user.address.city,
            street=user.address.street,
            postal_code=user.address.postal_code,
            iban=user.iban.value,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    @staticmethod
    def to_domain(model: UserModel) -> User:
        user = User.__new__(User)
        user._id = model.id
        user._first_name = model.first_name
        user._last_name = model.last_name
        user._email = Email(model.email)
        user._phone_number = PhoneNumber(model.phone_number)
        user._national_code = NationalCode(model.national_code)
        user._address = Address(model.country, model.city, model.street, model.postal_code)
        user._iban = IBAN(model.iban)
        user._is_active = model.is_active
        user._created_at = restore_utc(model.created_at)
        return user
