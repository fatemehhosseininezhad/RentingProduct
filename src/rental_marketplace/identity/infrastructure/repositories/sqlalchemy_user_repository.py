from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rental_marketplace.identity.application.exceptions import (
    NationalCodeAlreadyRegistered,
    PhoneNumberAlreadyRegistered,
)
from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.mappers import UserMapper
from rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models import UserModel
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber


class SQLAlchemyUserRepository(UserRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, user: User) -> None:
        try:
            self.session.add(UserMapper.to_model(user))
            self.session.flush()
        except IntegrityError as error:
            self.session.rollback()
            if self.exists_by_phone_number(user.phone_number):
                raise PhoneNumberAlreadyRegistered("Phone number is already registered.") from error
            if self.exists_by_national_code(user.national_code):
                raise NationalCodeAlreadyRegistered("National code is already registered.") from error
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

    def get_by_id(self, user_id: UUID) -> User | None:
        statement = select(UserModel).where(UserModel.id == user_id)
        model = self.session.execute(statement).scalar_one_or_none()
        return None if model is None else UserMapper.to_domain(model)
