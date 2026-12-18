from abc import ABC, abstractmethod
from datetime import datetime
from typing import Iterator, Protocol, runtime_checkable
from task_4 import Course, Student, Submission


class CourseEvent(ABC):
    """Абстрактный базовый класс для событий в журнале курса."""

    def __init__(self, student_id: str) -> None:
        self.student_id: str = student_id
        self.timestamp: datetime = datetime.now()

    @abstractmethod
    def describe(self) -> str:
        """Возвращает описание события."""
        ...


class SubmissionEvent(CourseEvent):
    """Событие: сдача лабораторной работы."""

    def __init__(self, submission: Submission) -> None:
        super().__init__(submission.student_id)
        self.submission: Submission = submission

    def describe(self) -> str:
        return (
            f"[{self.timestamp:%Y-%m-%d %H:%M}] Сдача: студент {self.student_id}, "
            f"лабораторная {self.submission.laboratory_id}, "
            f"попытка #{self.submission.attempt}, "
            f"балл {self.submission.score}"
        )


class Attendance(CourseEvent):
    """Событие: посещение занятия."""

    def __init__(self, student_id: str, topic: str) -> None:
        super().__init__(student_id)
        self.topic: str = topic

    def describe(self) -> str:
        return (
            f"[{self.timestamp:%Y-%m-%d %H:%M}] Посещение: студент {self.student_id}, "
            f"тема: {self.topic}"
        )


class CommentEvent(CourseEvent):
    """Событие: текстовый комментарий."""

    def __init__(self, student_id: str, text: str) -> None:
        super().__init__(student_id)
        self.text: str = text

    def describe(self) -> str:
        return (
            f"[{self.timestamp:%Y-%m-%d %H:%M}] Комментарий: студент {self.student_id}, "
            f"комментарий: {self.text}"
        )


class CourseJournal:
    """Журнал учебного курса.
    Хранит события в порядке добавления, поддерживает итерацию,
    индексацию и срезы."""

    def __init__(self, course: Course) -> None:
        self._course: Course = course
        self._events: list[CourseEvent] = []

    def add_event(self, event: CourseEvent) -> None:
        """Добавляет событие в журнал."""
        if not isinstance(event, CourseEvent):
            raise TypeError("Ожидается объект CourseEvent.")
        if event.student_id not in self._course:
            raise ValueError(
                f"Студент {event.student_id!r} не зарегистрирован на курсе."
            )
        self._events.append(event)

    def __len__(self) -> int:
        """Количество событий в журнале."""
        return len(self._events)

    def __iter__(self) -> Iterator[CourseEvent]:
        """Итерация по событиям журнала."""
        return iter(self._events)

    def __getitem__(self, index: int | slice) -> CourseEvent | list[CourseEvent]:
        """Доступ по индексу или срезу."""
        return self._events[index]

    def __contains__(self, event: CourseEvent) -> bool:
        """Проверка наличия события в журнале."""
        return event in self._events

    def __str__(self) -> str:
        lines = [f"Журнал курса '{self._course.title}' ({len(self._events)} событий):"]
        for event in self._events:
            lines.append(f"  {event.describe()}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"CourseJournal(course={self._course!r}, events_count={len(self._events)})"
        )

    def events_for_student(self, student_id: str) -> Iterator[CourseEvent]:
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type) -> Iterator[CourseEvent]:
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict:
        by_type: dict[str, int] = {}
        by_student: dict[str, int] = {}

        for event in self._events:
            type_name = type(event).__name__
            by_type[type_name] = by_type.get(type_name, 0) + 1

            sid = event.student_id
            by_student[sid] = by_student.get(sid, 0) + 1

        return {
            "course": self._course.title,
            "total_events": len(self._events),
            "by_type": by_type,
            "by_student": by_student,
        }


def render_timeline(events) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события."""
    lines = []
    for event in events:
        lines.append(event.describe())
    return "\n".join(lines)


@runtime_checkable
class ScoreView(Protocol):
    """Протокол для объектов, предоставляющих доступ к баллам.
    Объект должен поддерживать итерацию и возвращать числовые значения."""
    def __iter__(self) -> Iterator[float]:
        ...


class SubmissionScoreView:
    """Адаптер: извлекает только результаты событий-сдач.
    Поддерживает итерацию по баллам."""
    def __init__(self, events: list[CourseEvent]) -> None:
        self._events: list[CourseEvent] = events

    def __iter__(self) -> Iterator[float]:
        for event in self._events:
            if isinstance(event, SubmissionEvent):
                yield event.submission.score


class DeadlineEvent(CourseEvent):
    def __init__(self, student_id: str, laboratory_id: str, deadline: datetime) -> None:
        super().__init__(student_id)
        self.laboratory_id: str = laboratory_id
        self.deadline: datetime = deadline

    def describe(self) -> str:
        return (
            f"[{self.timestamp:%Y-%m-%d %H:%M}] Студент {self.student_id}: "
            f"дедлайн лабораторной {self.laboratory_id} — {self.deadline:%Y-%m-%d %H:%M}"
        )


class FilteredJournalView:
    """Представление журнала с фильтрацией событий.
    Принимает журнал и предикат, возвращает только подходящие события.
    Поддерживает повторный обход."""
    def __init__(self, journal: CourseJournal, predicate) -> None:
        self.journal: CourseJournal = journal
        self.predicate = predicate

    def __iter__(self) -> Iterator[CourseEvent]:
        for event in self.journal:
            if self.predicate(event):
                yield event

    def __len__(self) -> int:
        return sum(1 for _ in self)


if __name__ == "__main__":

    print("=== 1. Создание курса и студентов ===")
    course = Course("cs101", "Программирование на Python")

    stu1 = Student("stu_001", "Иванов И.И.")
    stu2 = Student("stu_002", "Петров А.С.")
    stu3 = Student("stu_003", "Сидоров П.П.")

    course.add_student(stu1)
    course.add_student(stu2)
    course.add_student(stu3)

    print(f"Курс: {course}")
    print(f"Студенты: {len(course)}")

    print("\n=== 2. Создание журнала ===")
    journal = CourseJournal(course)

    print("\n=== 3. Добавление событий ===")

    sub1 = Submission("stu_001", "lab_01", 1, 85.0, "хорошо")
    sub2 = Submission("stu_002", "lab_01", 1, 92.0)
    sub3 = Submission("stu_001", "lab_02", 1, 78.0)
    sub4 = Submission("stu_003", "lab_01", 1, 88.0)
    sub5 = Submission("stu_002", "lab_02", 2, 95.0)

    journal.add_event(SubmissionEvent(sub1))
    journal.add_event(SubmissionEvent(sub2))
    journal.add_event(SubmissionEvent(sub3))
    journal.add_event(SubmissionEvent(sub4))
    journal.add_event(SubmissionEvent(sub5))

    journal.add_event(AttendanceEvent("stu_001", "Введение в Python"))
    journal.add_event(AttendanceEvent("stu_002", "Введение в Python"))
    journal.add_event(AttendanceEvent("stu_003", "Введение в Python"))

    journal.add_event(CommentEvent("stu_001", "Отличная работа!"))
    journal.add_event(CommentEvent("stu_002", "Нужно доработать"))

    print(f"Добавлено событий: {len(journal)}")

    print("\n=== 4. Две попытки сдачи одной работы ===")
    sub_retry = Submission("stu_001", "lab_01", 2, 90.0)
    journal.add_event(SubmissionEvent(sub_retry))
    print(f"Вторая попытка stu_001 по lab_01: балл {sub_retry.score}")

    print("\n=== 5. События студента stu_001 ===")
    stu1_events = journal.events_for_student("stu_001")
    for event in stu1_events:
        print(f"  {event.describe()}")

    print("\n=== 6. Только сдачи (SubmissionEvent) ===")
    submission_events = [e for e in journal if isinstance(e, SubmissionEvent)]
    for event in submission_events:
        print(f"  {event.describe()}")

    print("\n=== 7. Срез журнала [2:5] ===")
    for event in journal[2:5]:
        print(f"  {event.describe()}")

    print("\n=== 8. Временная шкала (render_line) ===")
    for event in journal:
        print(f"  {render_timeline(journal)}")

    print("\n=== 9. Статистика по ScoreView ===")
    score_view = SubmissionScoreView(list(journal))
    scores = list(score_view)
    print(f"Все баллы: {scores}")
    print(f"Средний балл: {sum(scores) / len(scores):.2f}")
    print(f"Максимальный балл: {max(scores)}")
    print(f"Минимальный балл: {min(scores)}")

    print("\n=== 10. Проверка протокола ScoreView ===")
    print(f"isinstance(score_view, ScoreView): {isinstance(score_view, ScoreView)}")
    print(f"isinstance(journal, ScoreView): {isinstance(journal, ScoreView)}")

    print("\n=== Итог ===")
    print(journal.summary())

    print("=== Добавление DeadlineEvent ===")
    deadline = DeadlineEvent(
        "stu_001",
        "lab_03",
        datetime(2026, 12, 15, 23, 59)
    )
    journal.add_event(deadline)
    print(f"Добавлено событие: {deadline.describe()}")

    print("\n=== Фильтрация через именованную функцию ===")


    def is_submission(event: Event) -> bool:
        return isinstance(event, SubmissionEvent)


    submission_view = FilteredJournalView(journal, is_submission)
    print(f"Количество сдач: {len(submission_view)}")
    print("Первый обход:")
    for event in submission_view:
        print(f"  {event.describe()}")

    print("\nПовторный обход:")
    for event in submission_view:
        print(f"  {event.describe()}")

    print("\n=== Фильтрация через lambda ===")
    comment_view = FilteredJournalView(
        journal,
        lambda e: isinstance(e, CommentEvent)
    )
    print("Только комментарии:")
    for event in comment_view:
        print(f"  {event.describe()}")
