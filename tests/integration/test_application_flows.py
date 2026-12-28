from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.infrastructure.repositories.sqlalchemy_payout_repository import SQLAlchemyPayoutRepository
from rental_marketplace.rental.application.dto.request_rental_dto import RequestRentalDTO
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.rental.infrastructure.repositories.sqlalchemy_rental_repository import SQLAlchemyRentalRepository
from rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models import RentalModel
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database import configure_sqlite_transactions
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    configure_sqlite_transactions(engine)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as db_session:
        yield db_session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register(application, first_name, phone, national_code):
    return application.register_user.execute(
        first_name,
        "Tester",
        Email(f"{first_name.lower()}@example.com"),
        PhoneNumber(phone),
        NationalCode(national_code),
        Address("Iran", "Tehran", "Street", "1234567890"),
        IBAN("IR840629600000001003242000"),
        "integration-test-password",
    )


def request_rental(application, owner):
    advertisement = application.create_advertisement.execute(
        owner.id, "Camera", "Lens kit", Money(1200, "IRT"), 7
    )
    renter = register(application, "Renter", "09123456780", "0000000019")
    rental = application.request_rental.execute(
        RequestRentalDTO(
            advertisement.id,
            renter.id,
            RentalPeriod(date(2027, 1, 1), date(2027, 1, 4)),
            Address("Iran", "Tehran", "Pickup", "111"),
            Address("Iran", "Tehran", "Return", "222"),
        )
    )
    return advertisement, renter, rental


def test_composition_wires_payment_receipt_and_owner_settlement(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    payment = application.create_payment.execute(rental.id, renter.id)

    application.confirm_payment.execute(payment.id, "gateway-1")

    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.CONFIRMED
    payouts = SQLAlchemyPayoutRepository(session)
    assert payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.OWNER_SETTLEMENT) is None

    application.confirm_receipt.execute(rental.id, renter.id)
    payout = payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.OWNER_SETTLEMENT)

    assert payout is not None
    assert payout.recipient_id == owner.id
    assert payout.recipient_iban == owner.iban
    assert payout.amount == payment.amount

    application.event_bus.publish(
        PaymentSucceeded(payment.id, rental.id, renter.id, payment.amount)
    )
    assert payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.OWNER_SETTLEMENT).id == payout.id

    session.commit()
    processed = application.process_payout.execute(payout.id)
    session.commit()
    assert processed.status is PayoutStatus.COMPLETED
    assert processed.transaction_id is not None


def test_late_payment_creates_idempotent_renter_refund(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    payment = application.create_payment.execute(rental.id, renter.id)
    rental_model = session.get(RentalModel, rental.id)
    rental_model.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.flush()

    application.confirm_payment.execute(payment.id, "gateway-late")

    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.EXPIRED
    payouts = SQLAlchemyPayoutRepository(session)
    refund = payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.RENTER_REFUND)
    assert refund is not None
    assert refund.recipient_id == renter.id
    assert refund.amount == payment.amount

    application.event_bus.publish(
        PaymentSucceeded(payment.id, rental.id, renter.id, payment.amount)
    )
    assert payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.RENTER_REFUND).id == refund.id


def test_delivery_failure_creates_renter_refund(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    payment = application.create_payment.execute(rental.id, renter.id)
    application.confirm_payment.execute(payment.id, "gateway-1")

    application.mark_delivery_failed.execute(rental.id, renter.id)

    refund = SQLAlchemyPayoutRepository(session).get_by_rental_and_purpose(
        rental.id, PayoutPurpose.RENTER_REFUND
    )
    assert refund is not None
    assert refund.recipient_id == renter.id
    assert refund.amount == payment.amount
