from typing import Protocol

from rental_marketplace.payout.domain.aggregates.payout import Payout


class PayoutRepository(Protocol):
    def add(self, payout: Payout) -> None:
        ...
