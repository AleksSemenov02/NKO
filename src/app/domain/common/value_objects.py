from dataclasses import dataclass
from datetime import date

from app.domain.common.exceptions import DomainValidationError


@dataclass(frozen=True, slots=True)
class DateRange:
    """Включительный диапазон дат; конец не может быть раньше начала."""

    start: date
    end: date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise DomainValidationError("Дата окончания не может быть раньше даты начала")

    def contains(self, value: date) -> bool:
        return self.start <= value <= self.end
