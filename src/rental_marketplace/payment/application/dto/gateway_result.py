from dataclasses import dataclass
from enum import Enum


class GatewayResultStatus(Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


class PaymentRequestStatus(Enum):
    ACCEPTED = "accepted"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class PaymentRequestResult:
    status: PaymentRequestStatus
    authority: str | None = None
    redirect_url: str | None = None


@dataclass(frozen=True)
class PaymentVerificationResult:
    status: GatewayResultStatus
    authority: str
    amount: int | None = None
    transaction_id: str | None = None


class GatewayTimeout(TimeoutError):
    pass


class GatewayUnavailable(RuntimeError):
    pass
