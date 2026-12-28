from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, DateTime, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


class RentalModel(Base):
    __tablename__ = "rentals"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
    )

    advertisement_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    reservation_lock_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        unique=True,
    )

    renter_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    payment_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        unique=True,
    )

    owner_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    # Rental Period
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Daily Price
    daily_price_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    daily_price_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    # Total Price
    total_price_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    total_price_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    # Pickup Address
    pickup_country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    pickup_city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    pickup_street: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    pickup_postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Return Address
    return_country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    return_city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    return_street: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    return_postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    picked_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    return_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    delivery_failed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    returned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

class ReservationLockModel(Base):
    __tablename__ = "reservation_locks"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
    )

    advertisement_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    renter_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
