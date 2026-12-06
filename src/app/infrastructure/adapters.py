import secrets
import string
from datetime import datetime, UTC

from app.application.common.ports import Clock, IdGenerator


class SystemClock(Clock):
    def now(self) -> datetime:
        return datetime.now(UTC)


_ALPHABET = string.ascii_lowercase + string.digits


class PrefixedIdGenerator(IdGenerator):
    """Идентификаторы вида 'ind_x1y2z3a4b5' (криптостойкий случайный
    суффикс)."""

    def __init__(self, suffix_length: int = 10) -> None:
        self._length = suffix_length

    def new_id(self, prefix: str) -> str:
        suffix = "".join(secrets.choice(_ALPHABET) for _ in range(self._length))
        return f"{prefix}_{suffix}"
