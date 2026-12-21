import pytest

from course_tracker.exceptions import DuplicateError
from course_tracker.models import Course
from course_tracker.services import CourseService


def test_rejects_duplicate_student_id():
    service = CourseService(Course())
    service.add_student("s001", "Анна Смирнова", "P3120")
    with pytest.raises(DuplicateError):
        service.add_student("s001", "Другой Студент", "P3120")


def test_multiple_attempts_best_and_average_score():
    service = CourseService(Course())
    service.add_student("s001", "Анна Смирнова", "P3120")
    service.add_lab("lab_01", "Базовые типы", 100.0, "2026-10-15", "python")

    service.submit("s001", "lab_01", 60.0, "Попытка 1")
    service.submit("s001", "lab_01", 90.0, "Попытка 2")

    assert service.course.best_score_for_lab("s001", "lab_01") == 90.0
    assert service.course.average_score_for_student("s001") == pytest.approx(75.0)


def test_missing_labs_and_top_students():
    service = CourseService(Course())
    service.add_student("s001", "Анна Смирнова", "P3120")
    service.add_student("s002", "Иван Петров", "P3120")
    service.add_lab("lab_01", "Лаба 1", 100.0, "2026-10-15")
    service.add_lab("lab_02", "Лаба 2", 100.0, "2026-10-20")

    service.submit("s001", "lab_01", 80.0)
    service.submit("s002", "lab_01", 80.0)

    missing = [lab.lab_id for lab in service.course.missing_labs_for_student("s001")]
    assert missing == ["lab_02"]

    top = service.top_students(1)
    assert len(top) == 1
    assert top[0][0] == 80.0
    assert {st.student_id for st in top[0][1]} == {"s001", "s002"}
