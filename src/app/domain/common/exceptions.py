class DomainError(Exception):
    """Базовое доменное исключение. Слой API сам решает, в какой HTTP-код его map'ить."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DomainValidationError(DomainError):
    """Нарушение инварианта данных (-> 422)."""


class EntityNotFoundError(DomainError):
    """Сущность не найдена (-> 404)."""


class ReportIncompleteError(DomainError):
    """Отчёт неполон для утверждения (-> 400)."""


class ReportAlreadyApprovedError(DomainError):
    """Отчёт уже утверждён (-> 409)."""
