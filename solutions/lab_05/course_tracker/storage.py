"""Сохранение состояния, импорт/экспорт JSON и CSV, атомарная запись."""

from contextlib import contextmanager
import csv
import json
import os
from pathlib import Path
import tempfile

from course_tracker.exceptions import ValidationError
from course_tracker.models import Course, Student, Submission


@contextmanager
def atomic_write(target_path: str | Path, mode: str = "w", encoding: str = "utf-8"):
    """Контекстный менеджер атомарной записи через временный файл и os.replace."""
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, mode, encoding=encoding, newline="") as handle:
            yield handle
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def save_state(course: Course, state_path: str | Path = "data/state.json") -> None:
    """Сохраняет текущее состояние курса в JSON."""
    with atomic_write(state_path, "w", encoding="utf-8") as fh:
        json.dump(course.to_dict(), fh, ensure_ascii=False, indent=2)


def load_state(state_path: str | Path = "data/state.json") -> Course:
    """Загружает состояние курса из JSON или создаёт новый пустой курс."""
    path = Path(state_path)
    if not path.exists():
        return Course()
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return Course.from_dict(data)


def import_students_csv(course: Course, csv_path: str | Path) -> tuple[int, list[str]]:
    """Импортирует студентов из CSV. Возвращает (принято, список ошибок по строкам)."""
    path = Path(csv_path)
    if not path.exists():
        raise ValidationError(f"Файл не найден: {path}")

    accepted = 0
    errors: list[str] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=2):
            try:
                student = Student(
                    student_id=(row.get("student_id") or "").strip(),
                    full_name=(row.get("full_name") or "").strip(),
                    group=(row.get("group") or "").strip(),
                )
                course.add_student(student)
                accepted += 1
            except Exception as exc:
                errors.append(f"Строка {idx}: {exc}")
    return accepted, errors


def import_submissions_csv(course: Course, csv_path: str | Path) -> tuple[int, list[str]]:
    """Импортирует попытки сдачи из CSV. Возвращает (принято, список ошибок по строкам)."""
    path = Path(csv_path)
    if not path.exists():
        raise ValidationError(f"Файл не найден: {path}")

    accepted = 0
    errors: list[str] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=2):
            try:
                student_id = (row.get("student_id") or "").strip()
                lab_id = (row.get("lab_id") or "").strip()
                raw_score = (row.get("score") or "").strip()
                comment = (row.get("comment") or "").strip()
                if not raw_score:
                    raise ValidationError("Не указан score.")
                score = float(raw_score)
                course.add_submission(student_id=student_id, lab_id=lab_id, score=score, comment=comment)
                accepted += 1
            except Exception as exc:
                errors.append(f"Строка {idx}: {exc}")
    return accepted, errors


def export_json(course: Course, out_path: str | Path) -> None:
    """Экспортирует данные курса в JSON."""
    with atomic_write(out_path, "w", encoding="utf-8") as fh:
        json.dump(course.to_dict(), fh, ensure_ascii=False, indent=2)


def export_csv(course: Course, out_path: str | Path) -> None:
    """Экспортирует попытки сдачи в CSV."""
    fieldnames = ["student_id", "lab_id", "attempt_number", "score", "status", "submitted_at", "comment"]
    with atomic_write(out_path, "w", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for sub in course.submissions:
            writer.writerow(
                {
                    "student_id": sub.student_id,
                    "lab_id": sub.lab_id,
                    "attempt_number": sub.attempt_number,
                    "score": sub.score,
                    "status": sub.status,
                    "submitted_at": sub.submitted_at,
                    "comment": sub.comment,
                }
            )
