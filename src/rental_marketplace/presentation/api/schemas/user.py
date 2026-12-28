from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AddressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: str = Field(examples=["Iran"])
    city: str = Field(examples=["Tehran"])
    street: str = Field(examples=["Valiasr Street"])
    postal_code: str = Field(examples=["1234567890"])


class RegisterUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(examples=["Fatemeh"])
    last_name: str = Field(examples=["Hosseininejhad"])
    email: str = Field(examples=["fatemeh@example.com"])
    phone_number: str = Field(examples=["09123456789"])
    national_code: str = Field(examples=["1234567891"])
    password: str = Field(min_length=1, repr=False)
    address: AddressRequest
    iban: str = Field(examples=["IR820540102680020817909002"])


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str
    phone_number: str
    is_active: bool
    created_at: datetime
