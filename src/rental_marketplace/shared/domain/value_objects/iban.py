import re
from dataclasses import dataclass


@dataclass(frozen=True)
class IBAN:
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("IBAN must be a string.")

        normalized = "".join(self.value.split()).upper()

        if len(normalized) != 26:
            raise ValueError("Iranian IBAN must contain exactly 26 characters.")

        if not normalized.startswith("IR"):
            raise ValueError("Iranian IBAN must start with IR.")

        if not re.fullmatch(r"IR[0-9]{24}", normalized):
            raise ValueError("Iranian IBAN must contain only IR and 24 digits.")

        rearranged = normalized[4:] + normalized[:4]
        digits = "".join(
            str(ord(char) - ord("A") + 10) if char.isalpha() else char
            for char in rearranged
        )

        if int(digits) % 97 != 1:
            raise ValueError("Invalid Iranian IBAN checksum.")

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value
