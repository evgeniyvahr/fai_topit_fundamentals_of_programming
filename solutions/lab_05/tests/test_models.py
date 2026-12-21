import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Laboratory, Student, Submission


def test_student_created():
    student = Student("s001", "Анна Смирнова", "P3120")
    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group == "P3120"
    assert student.is_active is True


@pytest.mark.parametrize(
    ("sid", "name"),
    [
        ("", "Анна Смирнова"),
        ("   ", "Анна Смирнова"),
        ("s 01", "Анна Смирнова"),
        ("s001", ""),
        ("s001", "   "),
    ],
)
def test_student_rejects_empty_id_or_name(sid, name):
    with pytest.raises(ValidationError):
        Student(sid, name, "P3120")


def test_lab_created():
    lab = Laboratory("lab_01", "Базовые типы", "Описание", 100.0, "2026-10-15", {"Python", " types ", ""})
    assert lab.lab_id == "lab_01"
    assert lab.max_score == 100.0
    assert lab.tags == {"python", "types"}


def test_submission_rejects_out_of_range_score():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", lab_id="lab_01", attempt_number=1, score=101.0, max_score=100.0)
    with pytest.raises(ValidationError):
        Submission(student_id="s001", lab_id="lab_01", attempt_number=1, score=-1.0, max_score=100.0)
