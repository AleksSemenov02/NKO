from decimal import Decimal, ROUND_HALF_UP


def round_half_up(value: Decimal, places: int = 0) -> Decimal:
    """Математическое округление (0.5 -> вверх), в отличие от банковского
    round()."""
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
