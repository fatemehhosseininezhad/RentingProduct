
from dataclasses import dataclass


@dataclass(frozen=True)
class Address:
    country: str
    city: str
    street: str
    postal_code: str

    def __post_init__(self):
        fields = {
            "country": self.country,
            "city": self.city,
            "street": self.street,
            "postal_code": self.postal_code,
        }

        for field_name, value in fields.items():
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string.")

            normalized = value.strip()

            if not normalized:
                raise ValueError(f"{field_name} cannot be empty.")

            object.__setattr__(self, field_name, normalized)
