from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.identity.infrastructure.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as db_session:
        yield db_session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_user():
    return User(
        "Ada",
        "Lovelace",
        Email("ada@example.com"),
        PhoneNumber("09123456789"),
        NationalCode("1234567891"),
        Address("Iran", "Tehran", "Street", "123"),
        IBAN("IR840629600000001003242000"),
    )


def test_repository_persists_and_rehydrates_user_with_iban(session):
    repository = SQLAlchemyUserRepository(session)
    user = create_user()

    repository.add(user, "encoded-password-hash")
    result = repository.get_by_id(user.id)
    credentials = repository.get_credentials_by_email(user.email)

    assert result is not None
    assert credentials is not None
    assert credentials.password_hash == "encoded-password-hash"
    assert not hasattr(result, "password_hash")
    assert result.iban == user.iban
    assert repository.exists_by_phone_number(user.phone_number)
    assert repository.exists_by_national_code(user.national_code)
    assert repository.exists_by_email(user.email)


def test_repository_returns_none_for_unknown_user(session):
    assert SQLAlchemyUserRepository(session).get_by_id(uuid4()) is None
