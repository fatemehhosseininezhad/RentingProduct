from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AddressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: str = Field(default="Iran", examples=["Iran"])
    city: str = Field(default="Tehran", examples=["Tehran"])
    street: str = Field(default="Valiasr Street", examples=["Valiasr Street"])
    postal_code: str = Field(default="1234567890", examples=["1234567890"])


class RegisterUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(default="Fatemeh", examples=["Fatemeh"])
    last_name: str = Field(default="Hosseininejhad", examples=["Hosseininejhad"])
    email: str = Field(default="fatemeh@example.com", examples=["fatemeh@example.com"])
    phone_number: str = Field(default="09123456789", examples=["09123456789"])
    national_code: str = Field(default="1234567891", examples=["1234567891"])
    address: AddressRequest = Field(default_factory=AddressRequest)
    iban: str = Field(
        default="IR820540102680020817909002",
        examples=["IR820540102680020817909002"],
    )


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str
    phone_number: str
    is_active: bool
    created_at: datetime