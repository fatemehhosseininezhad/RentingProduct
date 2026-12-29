from datetime import datetime
from uuid import UUID

from typing import Literal

from pydantic import (
    AliasPath,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    field_validator,
    model_validator,
)

from rental_marketplace.advertisement.domain.aggregates.advertisement import Advertisement


class AdvertisementImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    advertisement_id: UUID
    image_url: str
    position: int
    created_at: datetime


class AdvertisementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    owner_id: UUID
    title: str
    description: str
    daily_price_amount: int = Field(
        validation_alias=AliasPath("daily_price", "amount")
    )
    daily_price_currency: str = Field(
        validation_alias=AliasPath("daily_price", "currency")
    )
    max_rental_days: int
    status: str
    created_at: datetime
    images: list[AdvertisementImageResponse] = Field(default_factory=list)

    @classmethod
    def from_advertisement(
        cls,
        advertisement: Advertisement,
    ) -> "AdvertisementResponse":
        return cls(
            id=advertisement.id,
            owner_id=advertisement.owner_id,
            title=advertisement.title,
            description=advertisement.description,
            daily_price_amount=advertisement.daily_price.amount,
            daily_price_currency=advertisement.daily_price.currency,
            max_rental_days=advertisement.max_rental_days,
            status=advertisement.status.value,
            created_at=advertisement.created_at,
            images=[
                AdvertisementImageResponse(
                    id=image.id,
                    advertisement_id=image.advertisement_id,
                    image_url=(
                        f"/api/v1/advertisements/{advertisement.id}/images/{image.id}"
                    ),
                    position=image.position,
                    created_at=image.created_at,
                )
                for image in advertisement.images
            ],
        )


class AdvertisementCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: str
    daily_price_amount: StrictInt = Field(gt=0)
    daily_price_currency: Literal["IRT", "IRR"]
    max_rental_days: StrictInt = Field(gt=0)

    @field_validator("title", "description")
    @classmethod
    def require_nonempty_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Advertisement text fields cannot be empty.")
        return value


class AdvertisementUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    description: str | None = None
    daily_price_amount: StrictInt | None = Field(default=None, gt=0)
    daily_price_currency: Literal["IRT", "IRR"] | None = None
    max_rental_days: StrictInt | None = Field(default=None, gt=0)

    @field_validator("title", "description")
    @classmethod
    def require_nonempty_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Advertisement text fields cannot be empty.")
        return value

    @model_validator(mode="after")
    def require_changes(self):
        if all(value is None for value in self.model_dump().values()):
            raise ValueError("At least one advertisement field must be provided.")
        return self


class AdvertisementAvailabilityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available: StrictBool
