"""Интерактивный консольный интерфейс (REPL) приложения CourseTracker."""

import shlex

from course_tracker.exceptions import CourseTrackerError
from course_tracker.services import CourseService
from course_tracker.storage import load_state
from course_tracker.utils import setup_logger

HELP_TEXT = """
Доступные команды:
  help
  exit
  student add <id> "<full_name>" <group>
  student list [id|name|group]
  student show <id>
  student deactivate <id>
  student activate <id>
  student search <query>
  lab add <id> "<title>" <max_score> <deadline> <tags>
  lab list
  lab show <id>
  lab search <query>
  submit <student_id> <lab_id> <score> "<comment>"
  submission accept <student_id> <lab_id> <attempt>
  submission reject <student_id> <lab_id> <attempt> "<comment>"
  history <student_id>
  report student <student_id>
  report group
  report lab <lab_id>
  report missing
  top <n>
  import students <path>
  import submissions <path>
  export json <path>
  export csv <path>
  save
  snapshot create
  snapshot restore
  undo
  memory
  memory profile
""".strip()


class CLI:
    """Консольный интерфейс, делегирующий операции в CourseService."""

    def __init__(self, service: CourseService) -> None:
        self.service = service

    def execute(self, line: str) -> bool:
        """Выполняет одну строку команды. Возвращает False при выходе."""
        tokens = shlex.split(line)
        if not tokens:
            return True

        cmd = tokens[0].lower()
        args = tokens[1:]

        match cmd:
            case "help":
                print(HELP_TEXT)
            case "exit":
                self.service.save()
                print("Состояние сохранено. До свидания!")
                return False
            case "student":
                self._handle_student(args)
            case "lab":
                self._handle_lab(args)
            case "submit":
                if len(args) < 3:
                    print("Использование: submit <student_id> <lab_id> <score> [comment]")
                    return True
                comment = args[3] if len(args) > 3 else ""
                sub = self.service.submit(args[0], args[1], float(args[2]), comment)
                print(f"Попытка #{sub.attempt_number} зарегистрирована (балл: {sub.score}).")
            case "submission":
                self._handle_submission(args)
            case "history":
                if not args:
                    print("Использование: history <student_id>")
                    return True
                for sub in self.service.history(args[0]):
                    print(
                        f"#{sub.attempt_number} | лаба: {sub.lab_id} | балл: {sub.score} | "
                        f"статус: {sub.status} | {sub.submitted_at} | {sub.comment}"
                    )
            case "report":
                self._handle_report(args)
            case "top":
                if not args:
                    print("Использование: top <n>")
                    return True
                tiers = self.service.top_students(int(args[0]))
                for idx, (score, students) in enumerate(tiers, start=1):
                    names = ", ".join(f"{s.full_name} ({s.student_id})" for s in students)
                    print(f"{idx}. {score} — {names}")
            case "import":
                self._handle_import(args)
            case "export":
                self._handle_export(args)
            case "save":
                self.service.save()
                print("Состояние сохранено.")
            case "snapshot":
                self._handle_snapshot(args)
            case "undo":
                self.service.undo()
                print("Последнее изменение отменено.")
            case "memory":
                profile = bool(args and args[0].lower() == "profile")
                info = self.service.memory_report(profile=profile)
                for k, v in info.items():
                    print(f"{k}: {v}")
            case _:
                print(f"Неизвестная команда: '{cmd}'. Введите help для просмотра команд.")
        return True

    def _handle_student(self, args: list[str]) -> None:
        if not args:
            print("Не указана подкоманда student.")
            return
        subcmd = args[0].lower()
        if subcmd == "add" and len(args) >= 4:
            st = self.service.add_student(args[1], args[2], args[3])
            print(f"Студент {st.student_id} ({st.full_name}) зарегистрирован.")
        elif subcmd == "list":
            sort_by = args[1].lower() if len(args) > 1 else "id"
            for st in self.service.list_students(sort_by):
                status = "активен" if st.is_active else "неактивен"
                print(f"{st.student_id} | {st.full_name} | {st.group} | {status}")
        elif subcmd == "show" and len(args) >= 2:
            st = self.service.show_student(args[1])
            print(st)
        elif subcmd == "deactivate" and len(args) >= 2:
            st = self.service.set_student_active(args[1], False)
            print(f"Студент {st.student_id} деактивирован.")
        elif subcmd == "activate" and len(args) >= 2:
            st = self.service.set_student_active(args[1], True)
            print(f"Студент {st.student_id} активирован.")
        elif subcmd == "search" and len(args) >= 2:
            for st in self.service.search_students(args[1]):
                print(f"{st.student_id} | {st.full_name} | {st.group}")
        else:
            print("Неверные аргументы команды student.")

    def _handle_lab(self, args: list[str]) -> None:
        if not args:
            print("Не указана подкоманда lab.")
            return
        subcmd = args[0].lower()
        if subcmd == "add" and len(args) >= 4:
            max_score = float(args[3])
            deadline = args[4] if len(args) > 4 else ""
            tags_raw = args[5] if len(args) > 5 else ""
            lab = self.service.add_lab(args[1], args[2], max_score, deadline, tags_raw)
            print(f"Лабораторная работа {lab.lab_id} добавлена.")
        elif subcmd == "list":
            for lab in self.service.list_labs():
                print(f"{lab.lab_id} | {lab.title} | макс: {lab.max_score} | теги: {', '.join(sorted(lab.tags))}")
        elif subcmd == "show" and len(args) >= 2:
            lab = self.service.show_lab(args[1])
            print(lab)
        elif subcmd == "search" and len(args) >= 2:
            for lab in self.service.search_labs(args[1]):
                print(f"{lab.lab_id} | {lab.title} | теги: {', '.join(sorted(lab.tags))}")
        else:
            print("Неверные аргументы команды lab.")

    def _handle_submission(self, args: list[str]) -> None:
        if len(args) < 4:
            print("Неверные аргументы команды submission.")
            return
        action = args[0].lower()
        student_id, lab_id, attempt = args[1], args[2], int(args[3])
        if action == "accept":
            sub = self.service.accept_submission(student_id, lab_id, attempt)
            print(f"Попытка #{sub.attempt_number} принята.")
        elif action == "reject":
            comment = args[4] if len(args) > 4 else ""
            sub = self.service.reject_submission(student_id, lab_id, attempt, comment)
            print(f"Попытка #{sub.attempt_number} отклонена.")
        else:
            print("Ожидалось accept или reject.")

    def _handle_report(self, args: list[str]) -> None:
        if not args:
            print("Не указан тип отчёта.")
            return
        kind = args[0].lower()
        if kind == "student" and len(args) >= 2:
            rep = self.service.report_student(args[1])
            print(
                f"Студент: {rep['student'].full_name} | попыток: {rep['attempts_count']} | "
                f"лучший: {rep['best_score']} | средний: {rep['avg_score']:.2f} | "
                f"не сдано: {', '.join(rep['missing_labs']) or 'нет'}"
            )
            print("Прогресс:", rep["progress"])
        elif kind == "group":
            for grp, stats in self.service.report_group().items():
                print(f"Группа {grp}: {stats}")
        elif kind == "lab" and len(args) >= 2:
            print(self.service.report_lab(args[1]))
        elif kind == "missing":
            missing = self.service.report_missing()
            for sid, labs in missing.items():
                print(f"{sid}: {', '.join(labs)}")
        else:
            print("Неверные аргументы команды report.")

    def _handle_import(self, args: list[str]) -> None:
        if len(args) < 2:
            print("Использование: import <students|submissions> <path>")
            return
        target, path = args[0].lower(), args[1]
        if target == "students":
            ok, errs = self.service.import_students(path)
        elif target == "submissions":
            ok, errs = self.service.import_submissions(path)
        else:
            print("Неизвестный объект импорта.")
            return
        print(f"Принято: {ok}, отклонено: {len(errs)}")
        for err in errs:
            print("  -", err)

    def _handle_export(self, args: list[str]) -> None:
        if len(args) < 2:
            print("Использование: export <json|csv> <path>")
            return
        fmt, path = args[0].lower(), args[1]
        if fmt == "json":
            self.service.export_json(path)
        elif fmt == "csv":
            self.service.export_csv(path)
        else:
            print("Поддерживаются только json и csv.")
            return
        print(f"Экспорт в {path} выполнен.")

    def _handle_snapshot(self, args: list[str]) -> None:
        if not args:
            print("Использование: snapshot <create|restore>")
            return
        action = args[0].lower()
        if action == "create":
            idx = self.service.create_snapshot()
            print(f"Снимок #{idx} создан.")
        elif action == "restore":
            self.service.restore_snapshot()
            print("Состояние восстановлено из снимка.")
        else:
            print("Ожидалось create или restore.")

    def run(self) -> None:
        print("CourseTracker 1.0")
        print("Введите help для просмотра команд.\n")
        while True:
            try:
                line = input("course-tracker> ")
            except (EOFError, KeyboardInterrupt):
                print()
                self.service.save()
                break

            try:
                should_continue = self.execute(line)
                if not should_continue:
                    break
            except (CourseTrackerError, ValueError) as exc:
                print(f"Ошибка: {exc}")


def main() -> None:
    setup_logger()
    course = load_state()
    service = CourseService(course)
    cli = CLI(service)
    cli.run()
