from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from rental_marketplace.presentation.api.schemas.user import AddressRequest
from rental_marketplace.rental.domain.aggregates.rental import Rental


class RentalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    advertisement_id: UUID
    start_date: date
    end_date: date
    pickup_address: AddressRequest
    return_address: AddressRequest


class RentalPeriodResponse(BaseModel):
    start_date: date
    end_date: date


class RentalAddressResponse(BaseModel):
    country: str
    city: str
    street: str
    postal_code: str


class RentalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    advertisement_id: UUID
    renter_id: UUID
    owner_id: UUID
    period: RentalPeriodResponse
    daily_price_amount: int
    daily_price_currency: str
    total_price_amount: int
    total_price_currency: str
    pickup_address: RentalAddressResponse
    return_address: RentalAddressResponse
    status: str
    created_at: datetime
    expires_at: datetime

    @classmethod
    def from_rental(cls, rental: Rental) -> "RentalResponse":
        return cls(
            id=rental.id,
            advertisement_id=rental.advertisement_id,
            renter_id=rental.renter_id,
            owner_id=rental.owner_id,
            period=RentalPeriodResponse(
                start_date=rental.period.start_date,
                end_date=rental.period.end_date,
            ),
            daily_price_amount=rental.daily_price.amount,
            daily_price_currency=rental.daily_price.currency,
            total_price_amount=rental.total_price.amount,
            total_price_currency=rental.total_price.currency,
            pickup_address=RentalAddressResponse(
                country=rental.pickup_address.country,
                city=rental.pickup_address.city,
                street=rental.pickup_address.street,
                postal_code=rental.pickup_address.postal_code,
            ),
            return_address=RentalAddressResponse(
                country=rental.return_address.country,
                city=rental.return_address.city,
                street=rental.return_address.street,
                postal_code=rental.return_address.postal_code,
            ),
            status=rental.status.value,
            created_at=rental.created_at,
            expires_at=rental.expires_at,
        )
