"""Модели предметной области и класс учебного курса."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterator

from course_tracker.exceptions import DuplicateError, NotFoundError, ValidationError

ALLOWED_STATUSES = {"submitted", "accepted", "rejected"}


def _normalize_tags(tags: set[str] | list[str] | tuple[str, ...] | None) -> set[str]:
    """Нормализует теги: убирает пробелы, приводит к нижнему регистру, отбрасывает пустые."""
    if not tags:
        return set()
    result: set[str] = set()
    for tag in tags:
        cleaned = str(tag).strip().lower()
        if cleaned:
            result.add(cleaned)
    return result


@dataclass
class Student:
    """Модель студента."""

    student_id: str
    full_name: str
    group: str
    registered_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    is_active: bool = True

    def __post_init__(self) -> None:
        if not self.student_id or not self.student_id.strip() or any(ch.isspace() for ch in self.student_id):
            raise ValidationError("ID студента не должен быть пустым и содержать пробелы.")
        if not self.full_name or not self.full_name.strip():
            raise ValidationError("Полное имя студента не должно быть пустым.")
        if not self.group or not self.group.strip():
            raise ValidationError("Учебная группа не должна быть пустой.")
        self.student_id = self.student_id.strip()
        self.full_name = self.full_name.strip()
        self.group = self.group.strip()

    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "full_name": self.full_name,
            "group": self.group,
            "registered_at": self.registered_at,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Student":
        return cls(
            student_id=data["student_id"],
            full_name=data["full_name"],
            group=data["group"],
            registered_at=data.get("registered_at", datetime.now().isoformat(timespec="seconds")),
            is_active=bool(data.get("is_active", True)),
        )


@dataclass
class Laboratory:
    """Модель лабораторной работы."""

    lab_id: str
    title: str
    description: str = ""
    max_score: float = 100.0
    deadline: str = ""
    tags: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.lab_id or not self.lab_id.strip() or any(ch.isspace() for ch in self.lab_id):
            raise ValidationError("ID лабораторной работы не должен быть пустым и содержать пробелы.")
        if not self.title or not self.title.strip():
            raise ValidationError("Название лабораторной работы не должно быть пустым.")
        if self.max_score <= 0:
            raise ValidationError("Максимальный результат должен быть положительным числом.")
        self.lab_id = self.lab_id.strip()
        self.title = self.title.strip()
        self.description = self.description.strip()
        self.deadline = self.deadline.strip()
        self.tags = _normalize_tags(self.tags)

    def to_dict(self) -> dict:
        return {
            "lab_id": self.lab_id,
            "title": self.title,
            "description": self.description,
            "max_score": self.max_score,
            "deadline": self.deadline,
            "tags": sorted(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Laboratory":
        return cls(
            lab_id=data["lab_id"],
            title=data["title"],
            description=data.get("description", ""),
            max_score=float(data["max_score"]),
            deadline=data.get("deadline", ""),
            tags=set(data.get("tags", [])),
        )


@dataclass
class Submission:
    """Модель попытки сдачи лабораторной работы."""

    student_id: str
    lab_id: str
    attempt_number: int
    score: float
    submitted_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    comment: str = ""
    status: str = "submitted"
    max_score: float = 100.0

    def __post_init__(self) -> None:
        if not self.student_id or not self.student_id.strip():
            raise ValidationError("Не указан ID студента.")
        if not self.lab_id or not self.lab_id.strip():
            raise ValidationError("Не указан ID лабораторной работы.")
        if self.attempt_number <= 0:
            raise ValidationError("Номер попытки должен быть положительным.")
        if self.max_score <= 0:
            raise ValidationError("Максимальный результат должен быть положительным.")
        if not (0.0 <= self.score <= self.max_score):
            raise ValidationError(f"Результат {self.score} вне допустимого диапазона [0, {self.max_score}].")
        if self.status not in ALLOWED_STATUSES:
            raise ValidationError(f"Недопустимый статус: {self.status}.")
        self.comment = self.comment.strip()

    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "lab_id": self.lab_id,
            "attempt_number": self.attempt_number,
            "score": self.score,
            "submitted_at": self.submitted_at,
            "comment": self.comment,
            "status": self.status,
            "max_score": self.max_score,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Submission":
        return cls(
            student_id=data["student_id"],
            lab_id=data["lab_id"],
            attempt_number=int(data["attempt_number"]),
            score=float(data["score"]),
            submitted_at=data.get("submitted_at", datetime.now().isoformat(timespec="seconds")),
            comment=data.get("comment", ""),
            status=data.get("status", "submitted"),
            max_score=float(data.get("max_score", 100.0)),
        )


class Course:
    """Агрегат учебного курса: хранит студентов, работы и попытки сдачи."""

    def __init__(self, title: str = "CourseTracker") -> None:
        self.title = title
        self.students: dict[str, Student] = {}
        self.labs: dict[str, Laboratory] = {}
        self.submissions: list[Submission] = []

    def __len__(self) -> int:
        return len(self.students)

    def __iter__(self) -> Iterator[Student]:
        return iter(self.students.values())

    def add_student(self, student: Student) -> Student:
        if student.student_id in self.students:
            raise DuplicateError(f"Студент с ID '{student.student_id}' уже зарегистрирован.")
        self.students[student.student_id] = student
        return student

    def get_student(self, student_id: str) -> Student:
        if student_id not in self.students:
            raise NotFoundError(f"Студент с ID '{student_id}' не найден.")
        return self.students[student_id]

    def add_lab(self, lab: Laboratory) -> Laboratory:
        if lab.lab_id in self.labs:
            raise DuplicateError(f"Лабораторная работа '{lab.lab_id}' уже существует.")
        self.labs[lab.lab_id] = lab
        return lab

    def get_lab(self, lab_id: str) -> Laboratory:
        if lab_id not in self.labs:
            raise NotFoundError(f"Лабораторная работа '{lab_id}' не найдена.")
        return self.labs[lab_id]

    def add_submission(self, student_id: str, lab_id: str, score: float, comment: str = "") -> Submission:
        student = self.get_student(student_id)
        lab = self.get_lab(lab_id)
        attempt_number = sum(
            1 for s in self.submissions if s.student_id == student.student_id and s.lab_id == lab.lab_id
        ) + 1
        submission = Submission(
            student_id=student.student_id,
            lab_id=lab.lab_id,
            attempt_number=attempt_number,
            score=score,
            comment=comment,
            status="submitted",
            max_score=lab.max_score,
        )
        self.submissions.append(submission)
        return submission

    def iter_student_submissions(self, student_id: str):
        """Генератор попыток конкретного студента."""
        self.get_student(student_id)
        for sub in self.submissions:
            if sub.student_id == student_id:
                yield sub

    def best_score_for_lab(self, student_id: str, lab_id: str) -> float | None:
        scores = [
            s.score for s in self.submissions if s.student_id == student_id and s.lab_id == lab_id
        ]
        return max(scores) if scores else None

    def average_score_for_student(self, student_id: str) -> float:
        subs = list(self.iter_student_submissions(student_id))
        if not subs:
            return 0.0
        return sum(s.score for s in subs) / len(subs)

    def missing_labs_for_student(self, student_id: str) -> list[Laboratory]:
        self.get_student(student_id)
        submitted_lab_ids = {s.lab_id for s in self.submissions if s.student_id == student_id}
        return [lab for lab_id, lab in self.labs.items() if lab_id not in submitted_lab_ids]

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "students": [s.to_dict() for s in self.students.values()],
            "labs": [lab.to_dict() for lab in self.labs.values()],
            "submissions": [sub.to_dict() for sub in self.submissions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Course":
        course = cls(title=data.get("title", "CourseTracker"))
        for s_data in data.get("students", []):
            student = Student.from_dict(s_data)
            course.students[student.student_id] = student
        for l_data in data.get("labs", []):
            lab = Laboratory.from_dict(l_data)
            course.labs[lab.lab_id] = lab
        for sub_data in data.get("submissions", []):
            course.submissions.append(Submission.from_dict(sub_data))
        return course
