
from dataclasses import dataclass


@dataclass(frozen=True)
class Email:
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("Email must be a string.")

        normalized = self.value.strip().lower()

        if not normalized:
            raise ValueError("Email cannot be empty.")

        if (
            "@" not in normalized
            or normalized.startswith("@")
            or normalized.endswith("@")
            or " " in normalized
        ):
            raise ValueError("Invalid email address.")

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value
