from dataclasses import dataclass
from enum import Enum


class TransferStatus(Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class TransferResult:
    status: TransferStatus
    transaction_id: str | None = None


class TransferTimeout(TimeoutError):
    pass
