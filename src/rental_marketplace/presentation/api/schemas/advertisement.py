from datetime import datetime
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, Field


class AdvertisementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
