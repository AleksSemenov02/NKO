from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class DeviationResult:
    deviation_pct: Decimal | None
    warning: str | None
