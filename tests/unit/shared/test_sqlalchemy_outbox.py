from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from rental_marketplace.shared.infrastructure.events.in_memory_event_bus import InMemoryEventBus
from rental_marketplace.shared.infrastructure.events.sqlalchemy_outbox import (
    OutboxEventPublisher,
    OutboxProcessor,
    SQLAlchemyOutboxRepository,
)
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.outbox_model import OutboxEventModel
from rental_marketplace.shared.integration_events.payment_succeeded import PaymentSucceeded
from rental_marketplace.shared.domain.value_objects.money import Money


def test_outbox_publishes_once_and_rollback_discards_event():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        publisher = OutboxEventPublisher(session)
        event = PaymentSucceeded(uuid4(), uuid4(), uuid4(), Money(500, "IRT"))
        publisher.publish(event)
        session.rollback()
        assert session.scalar(select(OutboxEventModel.id)) is None

        publisher.publish(event)
        bus = InMemoryEventBus()
        received = []
        bus.subscribe(PaymentSucceeded, received.append)
        processor = OutboxProcessor(SQLAlchemyOutboxRepository(session), bus)
        session.commit()

        assert processor.process_pending() == 1
        session.commit()
        assert processor.process_pending() == 0
        assert received == [event]
        record = session.scalar(select(OutboxEventModel))
        assert record.status == "processed"
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_failed_outbox_handler_remains_retryable():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        event = PaymentSucceeded(uuid4(), uuid4(), uuid4(), Money(500, "IRT"))
        OutboxEventPublisher(session).publish(event)
        calls = []

        def handle(received):
            calls.append(received)
            if len(calls) == 1:
                raise RuntimeError("temporary")

        bus = InMemoryEventBus()
        bus.subscribe(PaymentSucceeded, handle)
        processor = OutboxProcessor(SQLAlchemyOutboxRepository(session), bus)
        session.commit()

        assert processor.process_pending() == 0
        session.commit()
        assert processor.process_pending() == 1
        session.commit()
        assert len(calls) == 2
        assert session.scalar(select(OutboxEventModel)).status == "processed"
    Base.metadata.drop_all(engine)
    engine.dispose()
