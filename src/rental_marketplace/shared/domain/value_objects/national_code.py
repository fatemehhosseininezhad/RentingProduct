import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NationalCode:
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("National code must be a string.")

        code = self.value.strip()

        if not re.fullmatch(r"\d{10}", code):
            raise ValueError("National code must contain exactly 10 digits.")

        if len(set(code)) == 1:
            raise ValueError("Invalid Iranian national code.")

        factors = [10, 9, 8, 7, 6, 5, 4, 3, 2]

        checksum = sum(
            int(code[i]) * factors[i]
            for i in range(9)
        )

        remainder = checksum % 11
        last_digit = int(code[-1])

        expected = remainder if remainder < 2 else 11 - remainder

        if expected != last_digit:
            raise ValueError("Invalid Iranian national code.")

        object.__setattr__(self, "value", code)

    def __str__(self) -> str:
        return self.value