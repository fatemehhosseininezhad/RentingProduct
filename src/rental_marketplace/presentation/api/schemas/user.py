from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AddressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: str
    city: str
    street: str
    postal_code: str


class RegisterUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str
    last_name: str
    email: str
    phone_number: str
    national_code: str
    address: AddressRequest
    iban: str


class UserResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str
    phone_number: str
    is_active: bool
    created_at: datetime
