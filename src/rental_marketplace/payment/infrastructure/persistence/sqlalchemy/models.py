from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, Integer, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


class PaymentModel(Base):
    __tablename__ = "payments"
    __table_args__ = (
        Index(
            "uq_payments_rental_active",
            "rental_id",
            unique=True,
            sqlite_where=text("status IN ('pending', 'processing', 'succeeded', 'unknown')"),
            postgresql_where=text("status IN ('pending', 'processing', 'succeeded', 'unknown')"),
        ),
        Index("uq_payments_idempotency_key", "idempotency_key", unique=True),
        Index("uq_payments_gateway_authority", "gateway_authority", unique=True),
        Index("uq_payments_transaction_id", "transaction_id", unique=True),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
    )

    rental_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        index=True,
        nullable=False,
    )

    payer_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    gateway_name: Mapped[str | None] = mapped_column(String(50), nullable=True)

    gateway_authority: Mapped[str | None] = mapped_column(String(100), nullable=True)

    idempotency_key: Mapped[str] = mapped_column(String(36), nullable=False)

    transaction_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
