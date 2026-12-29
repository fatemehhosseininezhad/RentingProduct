from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base


class AdvertisementModel(Base):
    __tablename__ = "advertisements"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(4000), nullable=False)
    daily_price_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    daily_price_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    max_rental_days: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    images: Mapped[list["AdvertisementImageModel"]] = relationship(
        back_populates="advertisement",
        cascade="all, delete-orphan",
        order_by="AdvertisementImageModel.position",
    )


class AdvertisementImageModel(Base):
    __tablename__ = "advertisement_images"
    __table_args__ = (
        UniqueConstraint(
            "advertisement_id", "position", name="uq_advertisement_image_position"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    advertisement_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("advertisements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    advertisement: Mapped[AdvertisementModel] = relationship(back_populates="images")
