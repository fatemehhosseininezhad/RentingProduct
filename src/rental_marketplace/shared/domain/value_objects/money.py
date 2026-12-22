
from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    amount: int
    currency: str

    def __post_init__(self):
        if not isinstance(self.amount, int) or isinstance(self.amount, bool):
            raise TypeError("Amount must be an integer.")

        if self.amount < 0:
            raise ValueError("Amount cannot be negative.")

        if self.currency not in {"IRT", "IRR"}:
            raise ValueError("Currency must be IRT or IRR.")

    def to_rial(self) -> "Money":
        if self.currency == "IRR":
            return self

        return Money(self.amount * 10, "IRR")

    def to_toman(self) -> "Money":
        if self.currency == "IRT":
            return self

        if self.amount % 10 != 0:
            raise ValueError("Amount cannot be converted to whole tomans.")

        return Money(self.amount // 10, "IRT")
