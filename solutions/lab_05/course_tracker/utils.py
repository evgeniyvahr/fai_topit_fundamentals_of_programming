"""Вспомогательные утилиты, логирование и декораторы."""

from functools import wraps
import logging
from pathlib import Path
import time


def setup_logger(log_path: str = "data/course_tracker.log") -> logging.Logger:
    """Настраивает журналирование работы приложения в файл."""
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("course_tracker")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def log_action(func):
    """Декоратор для записи вызовов сервисных операций в журнал."""
    logger = logging.getLogger("course_tracker")

    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("OK %s (%.2f ms)", func.__name__, elapsed_ms)
            return result
        except Exception as exc:
            logger.warning("ERR %s: %s", func.__name__, exc)
            raise

    return wrapper
