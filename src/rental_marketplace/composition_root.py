from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator
from uuid import UUID

from sqlalchemy.orm import Session

from rental_marketplace.advertisement.application.use_cases.browse_advertisements import BrowseAdvertisements
from rental_marketplace.advertisement.application.use_cases.create_advertisement import CreateAdvertisement
from rental_marketplace.advertisement.application.use_cases.delete_advertisement_image import DeleteAdvertisementImage
from rental_marketplace.advertisement.application.use_cases.get_advertisement import GetAdvertisement
from rental_marketplace.advertisement.application.use_cases.get_advertisement_image import GetAdvertisementImage
from rental_marketplace.advertisement.application.use_cases.get_user_advertisements import GetUserAdvertisements
from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import SetAdvertisementAvailability
from rental_marketplace.advertisement.application.use_cases.upload_advertisement_images import UploadAdvertisementImages
from rental_marketplace.advertisement.application.use_cases.update_advertisement import UpdateAdvertisement
from rental_marketplace.advertisement.infrastructure.repositories.sqlalchemy_advertisement_repository import SQLAlchemyAdvertisementRepository
from rental_marketplace.advertisement.infrastructure.file_storage.local_file_storage import LocalFileStorage
from rental_marketplace.advertisement.domain.policies.advertisement_policy import AdvertisementPolicy
from rental_marketplace.config.settings import get_settings
from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.application.ports.access_token_service import AccessTokenService
from rental_marketplace.identity.application.ports.password_hasher import PasswordHasher
from rental_marketplace.identity.application.use_cases.authenticate_user import AuthenticateUser
from rental_marketplace.identity.application.use_cases.get_user import GetUser
from rental_marketplace.identity.application.use_cases.login_user import LoginUser
from rental_marketplace.identity.application.use_cases.register_user import RegisterUser
from rental_marketplace.identity.infrastructure.repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository
from rental_marketplace.identity.infrastructure.security.argon2_password_hasher import Argon2PasswordHasher
from rental_marketplace.identity.infrastructure.security.jwt_access_token_service import JWTAccessTokenService
from rental_marketplace.advertisement.application.ports.file_storage import FileStorage
from rental_marketplace.payment.application.use_cases.create_payment import CreatePayment
from rental_marketplace.payment.application.use_cases.get_payment import GetPayment
from rental_marketplace.payment.application.use_cases.get_user_payments import GetUserPayments
from rental_marketplace.payment.application.use_cases.initiate_payment import InitiatePayment
from rental_marketplace.payment.application.use_cases.verify_payment import VerifyPayment
from rental_marketplace.payment.application.use_cases.reconcile_payments import ReconcilePayments
from rental_marketplace.payment.application.ports.payment_gateway import PaymentGateway
from rental_marketplace.payment.infrastructure.gateways.fake_gateway import FakeGateway
from rental_marketplace.payment.infrastructure.gateways.zarinpal_gateway import ZarinpalGateway
from rental_marketplace.payment.infrastructure.readers.sqlalchemy_rental_reader import SQLAlchemyRentalReader
from rental_marketplace.payment.infrastructure.repositories.sqlalchemy_payment_repository import SQLAlchemyPaymentRepository
from rental_marketplace.payout.application.dto.recipient_data import RecipientData
from rental_marketplace.payout.application.event_handlers.payout_event_handlers import PayoutEventHandlers
from rental_marketplace.payout.application.ports.bank_transfer import BankTransfer
from rental_marketplace.payout.application.use_cases.create_payout import CreatePayout
from rental_marketplace.payout.application.use_cases.process_payout import ProcessPayout
from rental_marketplace.payout.application.use_cases.get_payout import GetPayout
from rental_marketplace.payout.application.use_cases.get_user_payouts import GetUserPayouts
from rental_marketplace.payout.infrastructure.repositories.sqlalchemy_payout_repository import SQLAlchemyPayoutRepository
from rental_marketplace.payout.application.use_cases.reconcile_payouts import ReconcilePayouts
from rental_marketplace.payout.infrastructure.bank_transfer.fake_bank_transfer import FakeBankTransfer
from rental_marketplace.rental.application.event_handlers.payment_succeeded_handler import PaymentSucceededHandler
from rental_marketplace.rental.application.use_cases.acquire_reservation_lock import AcquireReservationLock
from rental_marketplace.rental.application.use_cases.confirm_receipt import ConfirmReceipt
from rental_marketplace.rental.application.use_cases.confirm_return import ConfirmReturn
from rental_marketplace.rental.application.use_cases.expire_rental import ExpireRental
from rental_marketplace.rental.application.use_cases.get_rental import GetRental
from rental_marketplace.rental.application.use_cases.get_user_rentals import GetUserRentals
from rental_marketplace.rental.application.use_cases.mark_delivery_failed import MarkDeliveryFailed
from rental_marketplace.rental.application.use_cases.release_reservation_lock import ReleaseReservationLock
from rental_marketplace.rental.application.use_cases.request_rental import RequestRental
from rental_marketplace.rental.application.use_cases.request_return import RequestReturn
from rental_marketplace.rental.infrastructure.readers.sqlalchemy_advertisement_reader import SQLAlchemyAdvertisementReader
from rental_marketplace.rental.infrastructure.repositories.sqlalchemy_rental_repository import SQLAlchemyRentalRepository
from rental_marketplace.rental.infrastructure.repositories.sqlalchemy_reservation_lock_repository import SQLAlchemyReservationLockRepository
from rental_marketplace.shared.infrastructure.events.in_memory_event_bus import InMemoryEventBus
from rental_marketplace.shared.infrastructure.events.sqlalchemy_outbox import (
    OutboxEventPublisher,
    OutboxProcessor,
    SQLAlchemyOutboxRepository,
)
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.session import create_session
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded
from rental_marketplace.shared.integration_events.rental_completed import RentalCompleted
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_payment_rejected import RentalPaymentRejected
from rental_marketplace.refund.application.event_handlers.refund_event_handler import RefundEventHandler
from rental_marketplace.refund.application.use_cases.create_refund import CreateRefund
from rental_marketplace.refund.application.use_cases.process_refund import ProcessRefund
from rental_marketplace.refund.application.use_cases.reconcile_refunds import ReconcileRefunds
from rental_marketplace.refund.application.use_cases.get_refund import GetRefund
from rental_marketplace.refund.application.use_cases.get_user_refunds import GetUserRefunds
from rental_marketplace.refund.infrastructure.fake_refund_gateway import FakeRefundGateway
from rental_marketplace.refund.infrastructure.repositories.sqlalchemy_refund_repository import SQLAlchemyRefundRepository
from rental_marketplace.refund.application.ports.refund_gateway import RefundGateway

_local_bank_transfer = FakeBankTransfer()
_local_payment_gateway = FakeGateway()
_local_refund_gateway = FakeRefundGateway()


class IdentityRecipientReader:
    def __init__(self, users: UserRepository):
        self.users = users

    def get_by_id(self, recipient_id: UUID) -> RecipientData | None:
        user = self.users.get_by_id(recipient_id)
        if user is None:
            return None
        return RecipientData(user.id, user.iban)


@dataclass(frozen=True)
class Application:
    event_bus: InMemoryEventBus
    register_user: RegisterUser
    get_user: GetUser
    create_advertisement: CreateAdvertisement
    get_advertisement: GetAdvertisement
    get_user_advertisements: GetUserAdvertisements
    browse_advertisements: BrowseAdvertisements
    update_advertisement: UpdateAdvertisement
    set_advertisement_availability: SetAdvertisementAvailability
    request_rental: RequestRental
    get_rental: GetRental
    get_user_rentals: GetUserRentals
    confirm_receipt: ConfirmReceipt
    mark_delivery_failed: MarkDeliveryFailed
    request_return: RequestReturn
    confirm_return: ConfirmReturn
    expire_rental: ExpireRental
    create_payment: CreatePayment
    get_payment: GetPayment
    get_user_payments: GetUserPayments
    initiate_payment: InitiatePayment
    verify_payment: VerifyPayment
    reconcile_payments: ReconcilePayments
    create_payout: CreatePayout
    process_payout: ProcessPayout
    reconcile_payouts: ReconcilePayouts
    get_payout: GetPayout
    get_user_payouts: GetUserPayouts
    login_user: LoginUser
    authenticate_user: AuthenticateUser
    upload_advertisement_images: UploadAdvertisementImages
    delete_advertisement_image: DeleteAdvertisementImage
    get_advertisement_image: GetAdvertisementImage
    file_storage: FileStorage
    payment_gateway: PaymentGateway
    refund_gateway: RefundGateway | None
    create_refund: CreateRefund
    get_refund: GetRefund
    get_user_refunds: GetUserRefunds
    process_refund: ProcessRefund | None
    reconcile_refunds: ReconcileRefunds | None
    outbox_processor: OutboxProcessor


def build_application(
    session: Session,
    bank_transfer: BankTransfer | None = None,
    password_hasher: PasswordHasher | None = None,
    access_token_service: AccessTokenService | None = None,
    file_storage: FileStorage | None = None,
    payment_gateway: PaymentGateway | None = None,
    refund_gateway: RefundGateway | None = None,
) -> Application:
    event_bus = InMemoryEventBus()
    settings = get_settings()
    advertisement_policy = AdvertisementPolicy(settings.advertisement_max_images)
    advertisements = SQLAlchemyAdvertisementRepository(session, advertisement_policy)
    file_storage = file_storage or _get_local_file_storage()
    users = SQLAlchemyUserRepository(session)
    rentals = SQLAlchemyRentalRepository(session)
    reservation_locks = SQLAlchemyReservationLockRepository(session)
    payments = SQLAlchemyPaymentRepository(session)
    payouts = SQLAlchemyPayoutRepository(session)
    refunds = SQLAlchemyRefundRepository(session)
    outbox = SQLAlchemyOutboxRepository(session)
    event_publisher = OutboxEventPublisher(session)
    if payment_gateway is None:
        if getattr(settings, "payment_gateway", "fake").lower() == "zarinpal":
            if not getattr(settings, "zarinpal_merchant_id", None):
                raise ValueError("ZARINPAL_MERCHANT_ID must be configured.")
            payment_gateway = ZarinpalGateway(
                settings.zarinpal_merchant_id,
                getattr(settings, "zarinpal_sandbox", True),
                getattr(settings, "payment_timeout", 10),
            )
        else:
            payment_gateway = _local_payment_gateway
    if refund_gateway is None and isinstance(payment_gateway, FakeGateway):
        refund_gateway = _local_refund_gateway
    payment_rental_reader = SQLAlchemyRentalReader(session)
    password_hasher = password_hasher or Argon2PasswordHasher()
    access_token_service = access_token_service or JWTAccessTokenService()

    create_payout = CreatePayout(payouts)
    payment_succeeded_handler = PaymentSucceededHandler(rentals, event_publisher)
    payout_handlers = PayoutEventHandlers(IdentityRecipientReader(users), create_payout)
    create_refund = CreateRefund(payments, refunds)
    refund_handler = RefundEventHandler(payments, create_refund)
    event_bus.subscribe(PaymentSucceeded, payment_succeeded_handler.handle)
    event_bus.subscribe(RentalCompleted, payout_handlers.owner_settlement)
    event_bus.subscribe(RentalDeliveryFailed, refund_handler.handle)
    event_bus.subscribe(RentalPaymentRejected, refund_handler.handle)
    outbox_processor = OutboxProcessor(outbox, event_bus)

    acquire_lock = AcquireReservationLock(reservation_locks)
    release_lock = ReleaseReservationLock(reservation_locks)
    return Application(
        event_bus=event_bus,
        register_user=RegisterUser(users, password_hasher),
        get_user=GetUser(users),
        create_advertisement=CreateAdvertisement(advertisements, advertisement_policy),
        get_advertisement=GetAdvertisement(advertisements),
        get_user_advertisements=GetUserAdvertisements(advertisements),
        browse_advertisements=BrowseAdvertisements(advertisements),
        update_advertisement=UpdateAdvertisement(advertisements),
        set_advertisement_availability=SetAdvertisementAvailability(advertisements),
        request_rental=RequestRental(
            SQLAlchemyAdvertisementReader(session), rentals, acquire_lock, release_lock
        ),
        get_rental=GetRental(rentals),
        get_user_rentals=GetUserRentals(rentals),
        confirm_receipt=ConfirmReceipt(rentals, event_publisher),
        mark_delivery_failed=MarkDeliveryFailed(rentals, event_publisher),
        request_return=RequestReturn(rentals),
        confirm_return=ConfirmReturn(rentals, event_publisher),
        expire_rental=ExpireRental(rentals),
        create_payment=CreatePayment(payment_rental_reader, payments),
        get_payment=GetPayment(payments, payment_rental_reader),
        get_user_payments=GetUserPayments(payments),
        initiate_payment=InitiatePayment(
            CreatePayment(payment_rental_reader, payments),
            payments,
            payment_gateway,
            getattr(settings, "payment_callback_url", "http://localhost:8000/api/v1/payments/callback"),
        ),
        verify_payment=VerifyPayment(payments, payment_gateway, event_publisher),
        reconcile_payments=ReconcilePayments(
            payments, VerifyPayment(payments, payment_gateway, event_publisher)
        ),
        create_payout=create_payout,
        process_payout=ProcessPayout(
            payouts, bank_transfer if bank_transfer is not None else _local_bank_transfer
        ),
        reconcile_payouts=ReconcilePayouts(
            payouts, bank_transfer if bank_transfer is not None else _local_bank_transfer
        ),
        get_payout=GetPayout(payouts),
        get_user_payouts=GetUserPayouts(payouts),
        login_user=LoginUser(users, password_hasher, access_token_service),
        authenticate_user=AuthenticateUser(users, access_token_service),
        upload_advertisement_images=UploadAdvertisementImages(
            advertisements, file_storage
        ),
        delete_advertisement_image=DeleteAdvertisementImage(
            advertisements, file_storage
        ),
        get_advertisement_image=GetAdvertisementImage(advertisements, file_storage),
        file_storage=file_storage,
        payment_gateway=payment_gateway,
        refund_gateway=refund_gateway,
        create_refund=create_refund,
        get_refund=GetRefund(refunds, payments),
        get_user_refunds=GetUserRefunds(refunds),
        process_refund=(
            ProcessRefund(refunds, payments, refund_gateway)
            if refund_gateway is not None else None
        ),
        reconcile_refunds=(
            ReconcileRefunds(refunds, refund_gateway)
            if refund_gateway is not None else None
        ),
        outbox_processor=outbox_processor,
    )


def _get_local_file_storage() -> LocalFileStorage:
    return LocalFileStorage()


@contextmanager
def application_scope(
    bank_transfer: BankTransfer | None = None,
    sqlite_begin_mode: str = "DEFERRED",
) -> Iterator[Application]:
    session = create_session()
    application = None

    try:
        if hasattr(session, "connection"):
            session.connection(
                execution_options={"sqlite_begin_mode": sqlite_begin_mode}
            )

        application = build_application(session, bank_transfer)
        yield application
        session.commit()
        if hasattr(session, "begin_nested"):
            application.outbox_processor.process_pending()
            session.commit()

    except Exception:
        session.rollback()
        if application is not None:
            application.file_storage.rollback()
        raise

    else:
        application.file_storage.commit()

    finally:
        session.close()
