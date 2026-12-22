
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PhoneNumber:
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("Phone number must be a string.")

        normalized = self.value.strip()

        if normalized.startswith("+98"):
            normalized = "0" + normalized[3:]

        if not re.fullmatch(r"09\d{9}", normalized):
            raise ValueError("Invalid Iranian mobile number.")

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value
