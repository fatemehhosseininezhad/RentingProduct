from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from rental_marketplace.composition_root import build_application
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.infrastructure.repositories.sqlalchemy_payout_repository import SQLAlchemyPayoutRepository
from rental_marketplace.refund.infrastructure.repositories.sqlalchemy_refund_repository import SQLAlchemyRefundRepository
from rental_marketplace.payment.infrastructure.repositories.sqlalchemy_payment_repository import SQLAlchemyPaymentRepository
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
from rental_marketplace.payment.application.dto.gateway_result import GatewayResultStatus
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus


def pay(application, rental, renter):
    initiation = application.initiate_payment.execute(rental.id, renter.id)
    payment = initiation.payment
    application.payment_gateway.set_result(
        payment.gateway_authority,
        GatewayResultStatus.SUCCEEDED,
        payment.amount.amount,
        f"transaction-{payment.id}",
    )
    verified = application.verify_payment.execute(payment.gateway_authority)
    application.outbox_processor.process_pending()
    application.outbox_processor.repository.session.commit()
    return verified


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
    seed = int("".join(character for character in phone if character.isdigit()))
    account = f"{seed:022d}"
    check_digits = 98 - int(account + "182700") % 97
    return application.register_user.execute(
        first_name,
        "Tester",
        Email(f"{first_name.lower()}@example.com"),
        PhoneNumber(phone),
        NationalCode(national_code),
        Address("Iran", "Tehran", "Street", "1234567890"),
        IBAN(f"IR{check_digits:02d}{account}"),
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
    payment = pay(application, rental, renter)

    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.CONFIRMED
    payouts = SQLAlchemyPayoutRepository(session)
    assert payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.OWNER_SETTLEMENT) is None

    application.confirm_receipt.execute(rental.id, renter.id)
    application.request_return.execute(rental.id, renter.id)
    application.confirm_return.execute(rental.id, owner.id)
    application.outbox_processor.process_pending()
    session.commit()
    payout = payouts.get_by_rental_and_purpose(rental.id, PayoutPurpose.OWNER_SETTLEMENT)

    assert payout is not None
    assert payout.recipient_id == owner.id
    assert payout.recipient_iban == owner.iban
    assert payout.amount == payment.amount

    session.commit()
    processed = application.process_payout.execute(payout.id)
    session.commit()
    assert processed.status is PayoutStatus.COMPLETED
    assert processed.transaction_id is not None


def test_late_payment_creates_idempotent_renter_refund(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    initiation = application.initiate_payment.execute(rental.id, renter.id)
    payment = initiation.payment
    rental_model = session.get(RentalModel, rental.id)
    rental_model.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.flush()

    application.payment_gateway.set_result(
        payment.gateway_authority, GatewayResultStatus.SUCCEEDED,
        payment.amount.amount, f"transaction-{payment.id}",
    )
    application.verify_payment.execute(payment.gateway_authority)
    application.outbox_processor.process_pending()
    session.commit()

    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.EXPIRED
    refund = SQLAlchemyRefundRepository(session).get_by_payment_id(payment.id)
    assert refund is not None
    assert SQLAlchemyPaymentRepository(session).get_by_id(refund.payment_id).payer_id == renter.id
    assert refund.amount == payment.amount

    application.verify_payment.execute(payment.gateway_authority)
    application.outbox_processor.process_pending()
    session.commit()
    assert SQLAlchemyRefundRepository(session).get_by_payment_id(payment.id).id == refund.id


def test_delivery_failure_creates_renter_refund(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    payment = pay(application, rental, renter)

    application.mark_delivery_failed.execute(rental.id, renter.id)
    application.outbox_processor.process_pending()
    session.commit()

    refund = SQLAlchemyRefundRepository(session).get_by_payment_id(payment.id)
    assert refund is not None
    assert SQLAlchemyPaymentRepository(session).get_by_id(refund.payment_id).payer_id == renter.id
    assert refund.amount == payment.amount


def test_unknown_payment_request_is_reconciled_and_verified_before_rental_confirmation(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    application.payment_gateway.request_timeout = True
    initiation = application.initiate_payment.execute(rental.id, renter.id)
    payment = initiation.payment
    application.payment_gateway.request_timeout = False

    assert payment.status is PaymentStatus.UNKNOWN
    application.reconcile_payments.execute()
    session.expire_all()
    payment = application.get_payment.execute(payment.id, renter.id)
    assert payment.status is PaymentStatus.PROCESSING
    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.PENDING_PAYMENT

    application.payment_gateway.set_result(
        payment.gateway_authority, GatewayResultStatus.SUCCEEDED,
        payment.amount.amount, f"transaction-{payment.id}",
    )
    application.verify_payment.execute(payment.gateway_authority)
    application.verify_payment.execute(payment.gateway_authority)
    application.outbox_processor.process_pending()
    session.commit()

    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.CONFIRMED


def test_failed_payment_verification_does_not_confirm_rental(session):
    application = build_application(session)
    owner = register(application, "Owner", "09123456789", "1234567891")
    _, renter, rental = request_rental(application, owner)
    initiation = application.initiate_payment.execute(rental.id, renter.id)
    payment = initiation.payment
    application.payment_gateway.set_result(
        payment.gateway_authority, GatewayResultStatus.FAILED, payment.amount.amount
    )

    result = application.verify_payment.execute(payment.gateway_authority)

    assert result.status is PaymentStatus.FAILED
    assert SQLAlchemyRentalRepository(session).get_by_id(rental.id).status is RentalStatus.PENDING_PAYMENT
