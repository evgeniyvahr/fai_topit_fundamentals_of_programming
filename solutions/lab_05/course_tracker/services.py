"""Прикладной слой: операции курса, снимки, undo, отчёты и анализ памяти."""

import copy
import sys
import tracemalloc

from course_tracker.exceptions import NotFoundError, StateError, ValidationError
from course_tracker.models import Course, Laboratory, Student, Submission
from course_tracker.storage import (
    export_csv,
    export_json,
    import_students_csv,
    import_submissions_csv,
    save_state,
)
from course_tracker.utils import log_action


class CourseService:
    """Сервис управления курсом, историей изменений и отчётами."""

    def __init__(self, course: Course, state_path: str = "data/state.json") -> None:
        self.course = course
        self.state_path = state_path
        self._undo_stack: list[Course] = []
        self._snapshots: list[Course] = []

    def _push_undo(self) -> None:
        """Сохраняет независимую глубокую копию состояния перед изменением."""
        self._undo_stack.append(copy.deepcopy(self.course))

    @log_action
    def add_student(self, student_id: str, full_name: str, group: str) -> Student:
        self._push_undo()
        try:
            student = Student(student_id=student_id, full_name=full_name, group=group)
            return self.course.add_student(student)
        except Exception:
            self._undo_stack.pop()
            raise

    def list_students(self, sort_by: str = "id") -> list[Student]:
        key_map = {
            "id": lambda s: s.student_id.lower(),
            "name": lambda s: s.full_name.lower(),
            "group": lambda s: s.group.lower(),
        }
        if sort_by not in key_map:
            raise ValidationError("Параметр сортировки должен быть одним из: id, name, group.")
        return sorted(self.course.students.values(), key=key_map[sort_by])

    def show_student(self, student_id: str) -> Student:
        return self.course.get_student(student_id)

    @log_action
    def set_student_active(self, student_id: str, active: bool) -> Student:
        self._push_undo()
        try:
            student = self.course.get_student(student_id)
            student.is_active = active
            return student
        except Exception:
            self._undo_stack.pop()
            raise

    def search_students(self, query: str) -> list[Student]:
        q = query.strip().lower()
        return [
            s
            for s in self.course.students.values()
            if q in s.student_id.lower() or q in s.full_name.lower() or q in s.group.lower()
        ]

    @log_action
    def add_lab(
        self,
        lab_id: str,
        title: str,
        max_score: float,
        deadline: str,
        tags_raw: str = "",
        description: str = "",
    ) -> Laboratory:
        self._push_undo()
        try:
            tags = {t.strip().lower() for t in tags_raw.split(",") if t.strip()} if tags_raw else set()
            lab = Laboratory(
                lab_id=lab_id,
                title=title,
                description=description,
                max_score=max_score,
                deadline=deadline,
                tags=tags,
            )
            return self.course.add_lab(lab)
        except Exception:
            self._undo_stack.pop()
            raise

    def list_labs(self) -> list[Laboratory]:
        return sorted(self.course.labs.values(), key=lambda l: l.lab_id.lower())

    def show_lab(self, lab_id: str) -> Laboratory:
        return self.course.get_lab(lab_id)

    def search_labs(self, query: str) -> list[Laboratory]:
        q = query.strip().lower()
        return [
            lab
            for lab in self.course.labs.values()
            if q in lab.lab_id.lower()
            or q in lab.title.lower()
            or q in lab.description.lower()
            or any(q in tag for tag in lab.tags)
        ]

    @log_action
    def submit(self, student_id: str, lab_id: str, score: float, comment: str = "") -> Submission:
        self._push_undo()
        try:
            return self.course.add_submission(student_id=student_id, lab_id=lab_id, score=score, comment=comment)
        except Exception:
            self._undo_stack.pop()
            raise

    def _find_submission(self, student_id: str, lab_id: str, attempt_number: int) -> Submission:
        for sub in self.course.submissions:
            if sub.student_id == student_id and sub.lab_id == lab_id and sub.attempt_number == attempt_number:
                return sub
        raise NotFoundError(f"Попытка #{attempt_number} студента '{student_id}' по работе '{lab_id}' не найдена.")

    @log_action
    def accept_submission(self, student_id: str, lab_id: str, attempt_number: int) -> Submission:
        self._push_undo()
        try:
            sub = self._find_submission(student_id, lab_id, attempt_number)
            sub.status = "accepted"
            return sub
        except Exception:
            self._undo_stack.pop()
            raise

    @log_action
    def reject_submission(self, student_id: str, lab_id: str, attempt_number: int, comment: str = "") -> Submission:
        self._push_undo()
        try:
            sub = self._find_submission(student_id, lab_id, attempt_number)
            sub.status = "rejected"
            if comment:
                sub.comment = comment.strip()
            return sub
        except Exception:
            self._undo_stack.pop()
            raise

    def history(self, student_id: str) -> list[Submission]:
        return list(self.course.iter_student_submissions(student_id))

    def report_student(self, student_id: str) -> dict:
        student = self.course.get_student(student_id)
        subs = list(self.course.iter_student_submissions(student_id))
        scores = [s.score for s in subs]
        best = max(scores) if scores else 0.0
        avg = sum(scores) / len(scores) if scores else 0.0
        progress = {}
        for lab_id, lab in self.course.labs.items():
            b_score = self.course.best_score_for_lab(student_id, lab_id)
            progress[lab_id] = f"{b_score}/{lab.max_score}" if b_score is not None else f"не сдано/{lab.max_score}"
        missing = [lab.lab_id for lab in self.course.missing_labs_for_student(student_id)]
        return {
            "student": student,
            "attempts_count": len(subs),
            "best_score": best,
            "avg_score": avg,
            "progress": progress,
            "missing_labs": missing,
        }

    def _distribution(self, values: list[float]) -> dict[str, int]:
        buckets = {"0-49": 0, "50-74": 0, "75-89": 0, "90-100+": 0}
        for val in values:
            if val < 50:
                buckets["0-49"] += 1
            elif val < 75:
                buckets["50-74"] += 1
            elif val < 90:
                buckets["75-89"] += 1
            else:
                buckets["90-100+"] += 1
        return buckets

    def report_group(self) -> dict[str, dict]:
        groups: dict[str, list[float]] = {}
        for s in self.course.students.values():
            groups.setdefault(s.group, [])
            for sub in self.course.submissions:
                if sub.student_id == s.student_id:
                    groups[s.group].append(sub.score)
        result = {}
        for grp, scores in sorted(groups.items()):
            result[grp] = {
                "count": len(scores),
                "best": max(scores) if scores else 0.0,
                "avg": (sum(scores) / len(scores)) if scores else 0.0,
                "distribution": self._distribution(scores),
            }
        return result

    def report_lab(self, lab_id: str) -> dict:
        lab = self.course.get_lab(lab_id)
        scores = [s.score for s in self.course.submissions if s.lab_id == lab_id]
        return {
            "lab": lab,
            "attempts_count": len(scores),
            "best": max(scores) if scores else 0.0,
            "avg": (sum(scores) / len(scores)) if scores else 0.0,
            "distribution": self._distribution(scores),
        }

    def report_missing(self) -> dict[str, list[str]]:
        missing_map: dict[str, list[str]] = {}
        for student_id in self.course.students:
            missing_labs = [lab.lab_id for lab in self.course.missing_labs_for_student(student_id)]
            if missing_labs:
                missing_map[student_id] = missing_labs
        return missing_map

    def top_students(self, n: int) -> list[tuple[float, list[Student]]]:
        """Возвращает топ-N позиций рейтинга (с учётом нескольких лидеров при одинаковом балле)."""
        if n <= 0:
            raise ValidationError("Число позиций должно быть положительным.")
        scored: list[tuple[float, Student]] = []
        for s in self.course.students.values():
            total_best = sum(
                (self.course.best_score_for_lab(s.student_id, lab_id) or 0.0) for lab_id in self.course.labs
            )
            scored.append((total_best, s))

        scored.sort(key=lambda item: (-item[0], item[1].student_id))
        tiers: list[tuple[float, list[Student]]] = []
        for score, student in scored:
            if tiers and tiers[-1][0] == score:
                tiers[-1][1].append(student)
            else:
                if len(tiers) >= n:
                    break
                tiers.append((score, [student]))
        return tiers

    @log_action
    def import_students(self, path: str) -> tuple[int, list[str]]:
        self._push_undo()
        return import_students_csv(self.course, path)

    @log_action
    def import_submissions(self, path: str) -> tuple[int, list[str]]:
        self._push_undo()
        return import_submissions_csv(self.course, path)

    def export_json(self, path: str) -> None:
        export_json(self.course, path)

    def export_csv(self, path: str) -> None:
        export_csv(self.course, path)

    def save(self) -> None:
        save_state(self.course, self.state_path)

    @log_action
    def create_snapshot(self) -> int:
        self._snapshots.append(copy.deepcopy(self.course))
        return len(self._snapshots)

    @log_action
    def restore_snapshot(self) -> None:
        if not self._snapshots:
            raise StateError("Нет сохранённых снимков.")
        self.course = copy.deepcopy(self._snapshots[-1])

    @log_action
    def undo(self) -> None:
        if not self._undo_stack:
            raise StateError("Нет действий для отмены.")
        self.course = self._undo_stack.pop()

    def _iter_report_lines(self):
        for s in self.course.students.values():
            yield f"{s.student_id}: {s.full_name} ({s.group})"

    def memory_report(self, profile: bool = False) -> dict:
        was_tracing = tracemalloc.is_tracing()
        if not was_tracing:
            tracemalloc.start()
        current_mem, peak_mem = tracemalloc.get_traced_memory()
        if not was_tracing:
            tracemalloc.stop()

        list_report = list(self._iter_report_lines())
        gen_report = self._iter_report_lines()

        info = {
            "students_count": len(self.course.students),
            "labs_count": len(self.course.labs),
            "submissions_count": len(self.course.submissions),
            "students_dict_sizeof": sys.getsizeof(self.course.students),
            "labs_dict_sizeof": sys.getsizeof(self.course.labs),
            "submissions_list_sizeof": sys.getsizeof(self.course.submissions),
            "current_tracemalloc": current_mem,
            "peak_tracemalloc": peak_mem,
            "list_report_sizeof": sys.getsizeof(list_report),
            "gen_report_sizeof": sys.getsizeof(gen_report),
        }
        if profile:
            info["undo_stack_len"] = len(self._undo_stack)
            info["snapshots_len"] = len(self._snapshots)
        return info
