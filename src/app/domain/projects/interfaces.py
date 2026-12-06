from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class DeviationResult:
    deviation_pct: Decimal | None
    warning: str | None


class DeviationCalculator(ABC):
    @abstractmethod
    def calculate(
        self, value: Decimal, target_value: Decimal | None
    ) -> DeviationResult:
        """Отклонение факта от цели в процентах и предупреждение (если
        нужно)."""
