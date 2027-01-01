import json
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from rental_marketplace.payment.application.ports.event_publisher import EventPublisher
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.outbox_model import OutboxEventModel
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded
from rental_marketplace.shared.integration_events.rental_delivery_failed import RentalDeliveryFailed
from rental_marketplace.shared.integration_events.rental_payment_rejected import RentalPaymentRejected
from rental_marketplace.shared.integration_events.rental_receipt_confirmed import RentalReceiptConfirmed
from rental_marketplace.shared.integration_events.rental_completed import RentalCompleted


@dataclass(frozen=True)
class OutboxRecord:
    id: UUID
    event_type: str
    payload: str


class OutboxEventPublisher(EventPublisher):
    def __init__(self, session: Session):
        self.session = session

    def publish(self, event: object) -> None:
        event_type, payload = _encode_event(event)
        self.session.add(
            OutboxEventModel(
                id=uuid4(),
                event_type=event_type,
                payload=json.dumps(payload),
                status="pending",
                attempts=0,
                created_at=datetime.now(timezone.utc),
            )
        )
        self.session.flush()


class SQLAlchemyOutboxRepository:
    def __init__(self, session: Session):
        self.session = session

    def claim_next(self) -> OutboxRecord | None:
        pending = self.session.scalar(
            select(OutboxEventModel.id)
            .where(OutboxEventModel.status == "pending")
            .order_by(OutboxEventModel.created_at)
            .limit(1)
        )
        if pending is None:
            return None
        result = self.session.execute(
            update(OutboxEventModel)
            .where(OutboxEventModel.id == pending, OutboxEventModel.status == "pending")
            .values(status="processing", attempts=OutboxEventModel.attempts + 1)
        )
        if result.rowcount != 1:
            return None
        self.session.flush()
        model = self.session.get(OutboxEventModel, pending)
        return OutboxRecord(model.id, model.event_type, model.payload)

    def mark_processed(self, event_id: UUID) -> None:
        model = self.session.get(OutboxEventModel, event_id)
        if model is not None:
            model.status = "processed"
            model.processed_at = datetime.now(timezone.utc)
            model.last_error = None
            self.session.flush()

    def mark_failed(self, event_id: UUID, error: Exception) -> None:
        model = self.session.get(OutboxEventModel, event_id)
        if model is not None:
            model.status = "pending"
            model.last_error = str(error)[:2000]
            self.session.flush()

    def pending_count(self) -> int:
        return len(self.session.scalars(
            select(OutboxEventModel.id).where(OutboxEventModel.status == "pending")
        ).all())


class OutboxProcessor:
    def __init__(self, repository: SQLAlchemyOutboxRepository, event_bus):
        self.repository = repository
        self.event_bus = event_bus

    def process_pending(self, max_events: int = 100) -> int:
        processed = 0
        for _ in range(max_events):
            record = self.repository.claim_next()
            if record is None:
                break
            try:
                with self.repository.session.begin_nested():
                    self.event_bus.publish(_decode_event(record.event_type, record.payload))
                    self.repository.mark_processed(record.id)
                processed += 1
            except Exception as error:
                self.repository.mark_failed(record.id, error)
                break
        return processed


def _encode_event(event: object) -> tuple[str, dict]:
    if isinstance(event, PaymentSucceeded):
        return "PaymentSucceeded", {
            "payment_id": str(event.payment_id), "rental_id": str(event.rental_id),
            "payer_id": str(event.payer_id), "amount": event.amount.amount,
            "currency": event.amount.currency,
        }
    if isinstance(event, RentalPaymentRejected):
        return "RentalPaymentRejected", {
            "payment_id": str(event.payment_id), "rental_id": str(event.rental_id),
            "renter_id": str(event.renter_id), "amount": event.amount.amount,
            "currency": event.amount.currency,
        }
    if isinstance(event, RentalDeliveryFailed):
        return "RentalDeliveryFailed", {
            "rental_id": str(event.rental_id), "renter_id": str(event.renter_id),
            "amount": event.amount.amount, "currency": event.amount.currency,
        }
    if isinstance(event, RentalReceiptConfirmed):
        return "RentalReceiptConfirmed", {
            "rental_id": str(event.rental_id), "owner_id": str(event.owner_id),
            "amount": event.amount.amount, "currency": event.amount.currency,
        }
    if isinstance(event, RentalCompleted):
        return "RentalCompleted", {
            "rental_id": str(event.rental_id), "owner_id": str(event.owner_id),
            "amount": event.amount.amount, "currency": event.amount.currency,
        }
    raise TypeError(f"Unsupported outbox event: {type(event).__name__}.")


def _decode_event(event_type: str, payload: str) -> object:
    data = json.loads(payload)
    from rental_marketplace.shared.domain.value_objects.money import Money

    money = Money(data["amount"], data["currency"])
    if event_type == "PaymentSucceeded":
        return PaymentSucceeded(UUID(data["payment_id"]), UUID(data["rental_id"]), UUID(data["payer_id"]), money)
    if event_type == "RentalPaymentRejected":
        return RentalPaymentRejected(UUID(data["payment_id"]), UUID(data["rental_id"]), UUID(data["renter_id"]), money)
    if event_type == "RentalDeliveryFailed":
        return RentalDeliveryFailed(UUID(data["rental_id"]), UUID(data["renter_id"]), money)
    if event_type == "RentalReceiptConfirmed":
        return RentalReceiptConfirmed(UUID(data["rental_id"]), UUID(data["owner_id"]), money)
    if event_type == "RentalCompleted":
        return RentalCompleted(UUID(data["rental_id"]), UUID(data["owner_id"]), money)
    raise ValueError(f"Unsupported outbox event type: {event_type}.")
