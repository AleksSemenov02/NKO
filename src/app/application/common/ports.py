from abc import ABC, abstractmethod
from datetime import datetime
from typing import Generic, TypeVar

InputT = TypeVar("InputT", contravariant=True)
OutputT = TypeVar("OutputT", covariant=True)


class Clock(ABC):
    @abstractmethod
    def now(self) -> datetime:
        """Текущее время в UTC (aware datetime)."""


class IdGenerator(ABC):
    @abstractmethod
    def new_id(self, prefix: str) -> str:
        """Новый идентификатор вида '<prefix>_<суффикс>'."""


class UseCase(ABC, Generic[InputT, OutputT]):  # noqa: UP046
    """Базовый контракт сценария: одни входные данные (Input), один результат
    на выходе."""

    @abstractmethod
    def execute(self, input_data: InputT) -> OutputT: ...


class Seeder(ABC):
    """Идемпотентная загрузка начальных данных: повторный запуск ничего не
    дублирует."""

    @abstractmethod
    def seed(self) -> None: ...
