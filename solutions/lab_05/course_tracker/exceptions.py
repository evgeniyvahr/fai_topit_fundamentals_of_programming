"""Исключения предметной области CourseTracker."""


class CourseTrackerError(Exception):
    """Базовое исключение приложения."""


class ValidationError(CourseTrackerError):
    """Ошибка проверки инвариантов или входных данных."""


class DuplicateError(CourseTrackerError):
    """Попытка создать дубликат сущности."""


class NotFoundError(CourseTrackerError):
    """Сущность не найдена."""


class StateError(CourseTrackerError):
    """Ошибка состояния (например, пустой стек undo или снимков)."""
