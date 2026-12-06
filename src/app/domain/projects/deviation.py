from decimal import Decimal

from app.domain.common.rounding import round_half_up
from app.domain.projects.interfaces import DeviationCalculator
from app.domain.projects.results import DeviationResult

_HUNDRED = Decimal(100)

WARNING_NO_TARGET = "Целевое значение не задано"
WARNING_ZERO_TARGET = (
    "Целевое значение равно нулю: отклонение не может быть рассчитано"
)


class PercentDeviationCalculator(DeviationCalculator):
    """deviation_pct = 100 × (value − target_value) / target_value и warning
    при абсолютном отклонении > 30%"""

    def __init__(self, warning_threshold_pct: Decimal = Decimal(30)) -> None:
        self._threshold = warning_threshold_pct

    def calculate(
        self, value: Decimal, target_value: Decimal | None
    ) -> DeviationResult:
        if target_value is None:
            return DeviationResult(None, WARNING_NO_TARGET)
        if target_value == 0:
            return DeviationResult(None, WARNING_ZERO_TARGET)

        raw = _HUNDRED * (value - target_value) / target_value
        warning = None
        if abs(raw) > self._threshold:
            direction = "выше" if raw > 0 else "ниже"
            warning = (
                f"Фактическое значение {direction} целевого более чем "
                f"на {self._threshold:g}%"
            )
        return DeviationResult(round_half_up(raw, 2), warning)
