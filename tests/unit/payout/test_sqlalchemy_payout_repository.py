from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.mappers import PayoutMapper
from rental_marketplace.payout.infrastructure.persistence.sqlalchemy.models import PayoutModel
from rental_marketplace.payout.infrastructure.repositories.sqlalchemy_payout_repository import (
    SQLAlchemyPayoutRepository,
)
from rental_marketplace.shared.domain.value_objects.iban import IBAN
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
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as db_session:
        yield db_session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_repository_persists_and_reconstructs_payout(session):
    payout = Payout(
        uuid4(),
        uuid4(),
        IBAN("IR840629600000001003242000"),
        Money(600, "IRT"),
        PayoutPurpose.RENTER_REFUND,
    )
    payout.start_processing()
    payout.mark_as_failed()
    payout.start_processing()
    payout.mark_as_completed("bank-transfer-1")

    SQLAlchemyPayoutRepository(session).add(payout)
    model = session.execute(
        select(PayoutModel).where(PayoutModel.id == payout.id)
    ).scalar_one()
    restored = PayoutMapper.to_domain(model)

    assert restored.id == payout.id
    assert restored.rental_id == payout.rental_id
    assert restored.recipient_id == payout.recipient_id
    assert restored.recipient_iban == payout.recipient_iban
    assert restored.purpose is PayoutPurpose.RENTER_REFUND
    assert restored.amount == payout.amount
    assert restored.status is PayoutStatus.COMPLETED
    assert restored.transaction_id == "bank-transfer-1"
    assert restored.attempt_count == 2
    assert restored.created_at.replace(tzinfo=None) == payout.created_at.replace(tzinfo=None)
    assert restored.completed_at is not None
    assert restored.completed_at.replace(tzinfo=None) == payout.completed_at.replace(tzinfo=None)


def test_repository_claim_prevents_second_processing_attempt(session):
    payout = Payout(
        uuid4(), uuid4(), IBAN("IR840629600000001003242000"),
        Money(600, "IRT"), PayoutPurpose.OWNER_SETTLEMENT,
    )
    repository = SQLAlchemyPayoutRepository(session)
    repository.add(payout)

    claimed = repository.claim_for_processing(payout.id)
    duplicate_claim = repository.claim_for_processing(payout.id)

    assert claimed is not None
    assert claimed.status is PayoutStatus.PROCESSING
    assert duplicate_claim is None
