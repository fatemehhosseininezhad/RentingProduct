
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class RentalPeriod:
    start_date: date
    end_date: date

    def __post_init__(self):
        if self.start_date >= self.end_date:
            raise ValueError("Start date must be before end date.")

    @property
    def duration_days(self) -> int:
        return (self.end_date - self.start_date).days

    def overlaps(self, other: "RentalPeriod") -> bool:
        return (
            self.start_date < other.end_date
            and other.start_date < self.end_date
        )
