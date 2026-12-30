from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rental_marketplace.identity.application.exceptions import (
    EmailAlreadyRegistered,
    NationalCodeAlreadyRegistered,
    PhoneNumberAlreadyRegistered,
    IbanAlreadyRegistered,
)
from rental_marketplace.identity.application.dto.user_credentials import UserCredentials
from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.mappers import UserMapper
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models import UserModel
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber


class SQLAlchemyUserRepository(UserRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, user: User, password_hash: str) -> None:
        try:
            model = UserMapper.to_model(user)
            model.password_hash = password_hash
            self.session.add(model)
            self.session.flush()
        except IntegrityError as error:
            self.session.rollback()
            if self.exists_by_phone_number(user.phone_number):
                raise PhoneNumberAlreadyRegistered("Phone number is already registered.") from error
            if self.exists_by_national_code(user.national_code):
                raise NationalCodeAlreadyRegistered("National code is already registered.") from error
            if self.exists_by_email(user.email):
                raise EmailAlreadyRegistered("Email is already registered.") from error
            if self.exists_by_iban(user.iban):
                raise IbanAlreadyRegistered("IBAN is already registered.") from error
            raise
        except Exception:
            self.session.rollback()
            raise

    def exists_by_phone_number(self, phone_number: PhoneNumber) -> bool:
        statement = select(UserModel.id).where(
            UserModel.phone_number == phone_number.value
        )
        return self.session.execute(statement).scalar_one_or_none() is not None

    def exists_by_national_code(self, national_code: NationalCode) -> bool:
        statement = select(UserModel.id).where(
            UserModel.national_code == national_code.value
        )
        return self.session.execute(statement).scalar_one_or_none() is not None

    def exists_by_email(self, email: Email) -> bool:
        statement = select(UserModel.id).where(UserModel.email == email.value)
        return self.session.execute(statement).scalar_one_or_none() is not None

    def exists_by_iban(self, iban: IBAN) -> bool:
        statement = select(UserModel.id).where(
            UserModel.iban == iban.value
        )
        return self.session.execute(statement).scalar_one_or_none() is not None

    def get_credentials_by_email(self, email: Email) -> UserCredentials | None:
        statement = select(UserModel).where(UserModel.email == email.value)
        model = self.session.execute(statement).scalar_one_or_none()
        if model is None:
            return None
        return UserCredentials(UserMapper.to_domain(model), model.password_hash)

    def get_by_id(self, user_id: UUID) -> User | None:
        statement = select(UserModel).where(UserModel.id == user_id)
        model = self.session.execute(statement).scalar_one_or_none()
        return None if model is None else UserMapper.to_domain(model)
