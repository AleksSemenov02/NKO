from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints


def _reject_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("строка содержит недопустимый символ NUL")
    return value


_NO_NUL = AfterValidator(_reject_nul)


def _sc(max_length: int | None, *, required: bool) -> StringConstraints:
    return StringConstraints(
        strip_whitespace=True, min_length=1 if required else 0,
        max_length=max_length
    )


Str255 = Annotated[str, _sc(255, required=True), _NO_NUL]
Str100 = Annotated[str, _sc(100, required=True), _NO_NUL]
Str64 = Annotated[str, _sc(64, required=True), _NO_NUL]
Ident = Annotated[str, _sc(200, required=True), _NO_NUL]
Url = Annotated[str, _sc(None, required=True), _NO_NUL]
FreeText = Annotated[str, _sc(None, required=False), _NO_NUL]
Optional255 = Annotated[str, _sc(255, required=False), _NO_NUL]
Optional64 = Annotated[str, _sc(64, required=False), _NO_NUL]


class StrictRequest(BaseModel):
    """Базовый класс запросов: неизвестные поля запрещены (в т.ч. попытка
    передать ФИО)."""

    model_config = ConfigDict(extra="forbid")
