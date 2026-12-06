from abc import ABC, abstractmethod
from decimal import Decimal

from app.domain.projects.results import DeviationResult


class DeviationCalculator(ABC):
    @abstractmethod
    def calculate(
        self, value: Decimal, target_value: Decimal | None
    ) -> DeviationResult:
        """Отклонение факта от цели в процентах и предупреждение (если
        нужно)."""
