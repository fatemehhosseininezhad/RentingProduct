
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.infrastructure.repositories.sqlalchemy_payment_repository import (
    SQLAlchemyPaymentRepository,
)
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    SessionFactory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with SessionFactory() as db_session:
        yield db_session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def repository(session):
    return SQLAlchemyPaymentRepository(session)


def test_add_and_get_by_id(repository):
    rental_id = uuid4()
    payer_id = uuid4()

    payment = Payment(
        rental_id=rental_id,
        payer_id=payer_id,
        amount=Money(amount=100_000, currency="IRT"),
    )

    repository.add(payment)

    result = repository.get_by_id(payment.id)

    assert result is not None
    assert result.id == payment.id
    assert result.rental_id == rental_id
    assert result.payer_id == payer_id
    assert result.amount == payment.amount


def test_get_by_rental_id(repository):
    rental_id = uuid4()

    payment = Payment(
        rental_id=rental_id,
        payer_id=uuid4(),
        amount=Money(amount=100_000, currency="IRT"),
    )

    repository.add(payment)

    result = repository.get_by_rental_id(rental_id)

    assert result is not None
    assert result.id == payment.id


def test_get_by_id_returns_none_when_payment_does_not_exist(repository):
    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_by_rental_id_returns_none_when_payment_does_not_exist(repository):
    result = repository.get_by_rental_id(uuid4())

    assert result is None



def test_update_payment_status(repository):
    payment = Payment(
        rental_id=uuid4(),
        payer_id=uuid4(),
        amount=Money(amount=100_000, currency="IRT"),
    )

    repository.add(payment)

    payment.mark_processing("fake", "authority-123")
    payment.mark_succeeded("transaction-123")

    repository.update(payment)

    result = repository.get_by_id(payment.id)

    assert result is not None
    assert result.status == payment.status
    assert result.transaction_id == "transaction-123"
    assert result.paid_at is not None


def test_update_raises_error_when_payment_does_not_exist(repository):
    payment = Payment(
        rental_id=uuid4(),
        payer_id=uuid4(),
        amount=Money(amount=100_000, currency="IRT"),
    )

    with pytest.raises(ValueError, match="Payment does not exist"):
        repository.update(payment)
