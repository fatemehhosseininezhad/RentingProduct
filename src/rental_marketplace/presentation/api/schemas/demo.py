from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DemoPaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rental_id: UUID


class DemoOutcomeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["success", "failure", "timeout", "unknown", "wrong_amount", "duplicate_callback"]


class DemoTransferOutcomeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["success", "failure", "timeout"]
