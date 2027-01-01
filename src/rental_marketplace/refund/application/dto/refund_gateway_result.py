from dataclasses import dataclass
from enum import Enum


class RefundGatewayStatus(Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RefundGatewayResult:
    status: RefundGatewayStatus
    reference: str | None = None
    transaction_id: str | None = None
