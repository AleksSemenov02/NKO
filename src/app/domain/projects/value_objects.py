import re
from dataclasses import dataclass

from app.domain.common.exceptions import DomainValidationError

PSEUDONYM_PATTERN = r"P-[0-9a-fA-F]{8}"
GRANT_ID_PATTERN = r"ФПГ-[0-9]{4}-[0-9]+"

_PSEUDONYM_RE = re.compile(PSEUDONYM_PATTERN)
_GRANT_ID_RE = re.compile(GRANT_ID_PATTERN)


@dataclass(frozen=True, slots=True)
class Pseudonym:
    """Обезличенный идентификатор участника: P-<8 hex>. Нормализуется к нижнему регистру."""

    value: str

    def __post_init__(self) -> None:
        if not _PSEUDONYM_RE.fullmatch(self.value):
            raise DomainValidationError("Псевдоним должен иметь формат P-<8 hex-символов>")
        object.__setattr__(self, "value", "P-" + self.value[2:].lower())

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class GrantId:
    """Номер гранта ФПГ: ФПГ-<год>-<номер>."""

    value: str

    def __post_init__(self) -> None:
        if not _GRANT_ID_RE.fullmatch(self.value):
            raise DomainValidationError("fpg_grant_id должен иметь формат ФПГ-<год>-<номер>")

    def __str__(self) -> str:
        return self.value
