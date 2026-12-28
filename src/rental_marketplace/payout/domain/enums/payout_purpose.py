from enum import Enum


class PayoutPurpose(Enum):
    OWNER_SETTLEMENT = "owner_settlement"
    RENTER_REFUND = "renter_refund"
