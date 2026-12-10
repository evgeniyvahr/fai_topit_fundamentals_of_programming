from dataclasses import dataclass, field
from typing import Iterator


def _validate_identifier(identifier: str, name: str = "идентификатор") -> None:
    """Проверяет, что идентификатор — непустая строка."""
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError(f"{name} не может быть пустой строкой")


def _validate_student_id(student_id: str) -> bool:
    """Статическая проверка корректности идентификатора студента.
    Принимает формат: буквы/цифры/подчёркивания"""
    if not isinstance(student_id, str):
        return False
    return all(c.isalnum() or c == "_" for c in student_id)


@dataclass
class Submission:
    """Сдача одной лабораторной работы.
    Атрибуты:
        student_id: идентификатор студента.
        laboratory_id: идентификатор лабораторной работы.
        attempt: номер попытки (положительное целое).
        score: результат в баллах (0..100).
        comment: необязательный комментарий преподавателя."""
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        """Проверка инвариантов после создания объекта."""
        _validate_identifier(self.student_id, "student_id")
        _validate_identifier(self.laboratory_id, "laboratory_id")
        if not isinstance(self.attempt, int) or self.attempt <= 0:
            raise ValueError("Параметр attempt должен быть положительным")
        if not isinstance(self.score, float) or not (0 <= self.score <= 100):
            raise ValueError("Параметр score должен находиться в диапазоне от 0 до 100")

    def __eq__(self, other: object) -> bool:
        """Сравнение по содержимому."""
        if not isinstance(other, Submission):
            return NotImplemented
        return (
                self.student_id == other.student_id
                and self.laboratory_id == other.laboratory_id
                and self.attempt == other.attempt
                and self.score == other.score
                and self.comment == other.comment
        )

    def __lt__(self, other: "Submission") -> bool:
        """Сортировка: сначала по номеру попытки, затем по результату (по возрастанию)."""
        if not isinstance(other, Submission):
            return NotImplemented
        if self.attempt != other.attempt:
            return self.attempt < other.attempt
        return self.score < other.score


class Student:
    """Студент с историей сдач лабораторных работ.
    Атрибуты:
        student_id: идентификатор студента.
        name: имя студента."""
    def __init__(self, student_id: str, name: str) -> None:
        _validate_identifier(student_id, "student_id")
        if not _validate_student_id(student_id):
            raise ValueError("Некорректный идентификатор студента: {student_id!r}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Имя не может быть пустым")

        self.student_id: str = student_id
        self.name: str = name
        self._submissions: list[Submission] = []

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> "Student":
        """Создаёт студента из полного имени (Фамилия Имя Отчество).
        В качестве отображаемого имени используется Фамилия + инициалы."""
        parts = full_name.strip().split()
        if len(parts) < 3:
            raise ValueError("Нужно полное имя")
        short_name = f"{parts[0]} {parts[1][0]}.{parts[2][0]}"
        return cls(student_id, short_name)

    @staticmethod
    def is_valid_student_id(student_id: str) -> bool:
        """Проверяет корректность идентификатора студента."""
        return _validate_student_id(student_id)

    def add_submission(self, submission: Submission) -> None:
        """Добавляет сдачу в историю студента."""
        if not isinstance(submission, Submission):
            raise TypeError("Нужен объект Submission")
        if submission.student_id != self.student_id:
            raise ValueError(f"student_id сдачи ({submission.student_id}) не совпадает с id студента "
                             f"({self.student_id})")
        self._submissions.append(submission)

    @property
    def submissions(self) -> tuple[Submission, ...]:
        """Возвращает копию списка сдач (неизменяемую)."""
        return tuple(self._submissions)

    @property
    def average_score(self) -> float:
        """Средний балл по всем сдачам."""
        if not self._submissions:
            return 0.0
        return sum(s.score for s in self._submissions) / len(self._submissions)

    def best_score(self, laboratory_id: str) -> float:
        """Лучший результат по конкретной лабораторной работе."""
        scores = [s.score for s in self._submissions if s.laboratory_id == laboratory_id]
        return max(scores) if scores else 0.0

    def __len__(self) -> int:
        """Количество попыток."""
        return len(self._submissions)

    def __iter__(self) -> Iterator[Submission]:
        """Обход работ студента (в порядке добавления)."""
        return iter(self._submissions)

    def __repr__(self) -> str:
        return f"Student(student_id={self.student_id!r}, name={self.name!r})"

    def __str__(self) -> str:
        return f"{self.name} ({self.student_id}) - сдач: {len(self._submissions)}"


class Course:
    """Курс, хранящий зарегистрированных студентов.
    Студенты хранятся в словаре по идентификатору."""
    def __init__(self, course_id: str, title: str) -> None:
        _validate_identifier(course_id, "course_id")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Название курса не может быть пустым")
        self.course_id: str = course_id
        self.title: str = title
        self._students: dict[str, Student] = {}

    def add_student(self, student: Student) -> None:
        """Регистрирует студента на курсе."""
        if not isinstance(student, Student):
            raise TypeError("Нужен объект Student")
        if student.student_id in self._students:
            raise ValueError(f"Студент {student.student_id} уже на курсе")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента по идентификатору."""
        if student_id not in self._students:
            raise KeyError(f"Студент {student_id!r} не найден")
        return self._students[student_id]

    def submit(self, submission: Submission) -> None:
        """Добавляет сдачу соответствующему студенту курса."""
        student = self.get_student(submission.student_id)
        student.add_submission(submission)

    def top_students(self, limit: int = 3) -> list[Student]:
        """Возвращает n лучших студентов по среднему баллу."""
        if limit <= 0:
            raise ValueError("limit должен быть положительным")
        ranked = sorted(self._students.values(), key=lambda s: s.average_score, reverse=True)
        return ranked[:limit]

    def __contains__(self, student_id: str) -> bool:
        """Проверка регистрации студента по идентификатору."""
        return student_id in self._students

    def __len__(self) -> int:
        """Число зарегистрированных студентов."""
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        """Обход студентов курса."""
        return iter(self._students.values())


if __name__ == "__main__":
    print("=== Submission ===")
    s1 = Submission("stu_001", "lab_01", 1, 85.0, "хорошо")
    s2 = Submission("stu_001", "lab_01", 2, 92.0)
    print(s1)
    print(s2)
    print(f"s1 == s2: {s1 == s2}")
    print(f"s1 == Submission(...): {s1 == Submission('stu_001', 'lab_01', 1, 85.0, 'хорошо')}")

    subs = [
        Submission("s", "l", 2, 70.0),
        Submission("s", "l", 1, 60.0),
        Submission("s", "l", 1, 80.0),
        Submission("s", "l", 2, 90.0),
    ]
    print(f"\nДо сортировки: {[s.attempt for s in subs]}")
    subs_sorted = sorted(subs)
    print(f"После сортировки: {[(s.attempt, s.score) for s in subs_sorted]}")

    print("\n=== Student ===")
    stu = Student("stu_001", "Иванов И.И.")
    stu.add_submission(s1)
    stu.add_submission(s2)
    stu.add_submission(Submission("stu_001", "lab_02", 1, 70.0))

    print(f"str(stu):  {stu}")
    print(f"repr(stu): {repr(stu)}")
    print(f"len(stu):  {len(stu)}")
    print(f"average_score: {stu.average_score:.2f}")
    print(f"best_score('lab_01'): {stu.best_score('lab_01')}")
    print(f"best_score('lab_99'): {stu.best_score('lab_99')}")

    print(f"\nsubmissions (tuple): {stu.submissions}")
    try:
        stu.submissions.append(Submission("stu_001", "lab_03", 1, 100.0))
    except AttributeError as exc:
        print(f"  Попытка изменить submissions: {exc}")

    print("\nОбход студента (iter):")
    for sub in stu:
        print(f"  {sub}")

    print("\nfrom_full_name:")
    stu2 = Student.from_full_name("stu_002", "Петров Алексей Сергеевич")
    print(f"  {stu2}")

    print(f"\nStudent.is_valid_student_id('stu_001'): {Student.is_valid_student_id('stu_001')}")
    print(f"Student.is_valid_student_id('ab'):      {Student.is_valid_student_id('ab')}")
    print(f"Student.is_valid_student_id('a b'):     {Student.is_valid_student_id('a b')}")

    print("\n=== Course ===")
    course = Course("cs101", "Программирование на Python")
    course.add_student(stu)
    course.add_student(stu2)

    print(f"str(course):  {course}")
    print(f"repr(course): {repr(course)}")
    print(f"len(course):  {len(course)}")

    course.submit(Submission("stu_002", "lab_01", 1, 95.0))
    course.submit(Submission("stu_002", "lab_01", 2, 88.0))

    print(f"\n'stu_001' in course: {'stu_001' in course}")
    print(f"'stu_999' in course: {'stu_999' in course}")

    print(f"\nget_student('stu_001'): {course.get_student('stu_001')}")

    print("\ntop_students(2):")
    for s in course.top_students(2):
        print(f"  {s.name}: средний балл {s.average_score:.2f}")

    print("\nОбход курса (iter):")
    for s in course:
        print(f"  {s}")

    print("\n=== Стандартные функции ===")
    print(f"len(course):       {len(course)}")
    print(f"len(stu):          {len(stu)}")
    print(f"iter(course):      {list(iter(course))}")
    print(f"iter(stu):         {list(iter(stu))}")
    print(f"'stu_001' in course: {'stu_001' in course}")
    print(f"'stu_999' in course: {'stu_999' in course}")
