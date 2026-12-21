# Отчёт по лабораторной работе CourseTracker

## Диаграмма классов
```mermaid
classDiagram
    class Student {
        +str student_id
        +str full_name
        +str group
        +str registered_at
        +bool is_active
    }
    class Laboratory {
        +str lab_id
        +str title
        +str description
        +float max_score
        +str deadline
        +set~str~ tags
    }
    class Submission {
        +str student_id
        +str lab_id
        +int attempt_number
        +float score
        +str submitted_at
        +str comment
        +str status
        +float max_score
    }
    class Course {
        +str title
        +dict~str, Student~ students
        +dict~str, Laboratory~ labs
        +list~Submission~ submissions
        +add_student()
        +add_lab()
        +add_submission()
    }
    Course "1" --> "*" Student
    Course "1" --> "*" Laboratory
    Course "1" --> "*" Submission
```

## Диаграмма зависемостей модулей
```mermaid
flowchart TD
    __main__ --> cli
    cli --> services
    cli --> storage
    cli --> utils
    cli --> exceptions
    services --> models
    services --> storage
    services --> exceptions
    services --> utils
    storage --> models
    storage --> exceptions
    models --> exceptions
```

## Обоснование коллекций
 - dict[str, Student] и dict[str, Laboratory] — быстрый доступ по уникальному идентификатору за O(1) и контроль уникальности ключей.
 - list[Submission] — сохранение хронологического порядка всех попыток сдачи и последовательный проход по истории.
 - set[str] для тегов — автоматическое исключение дубликатов и быстрая проверка наличия тега.

## Псевдокод и сложность двух алгоритмов
1) Поиск по лабораторным работам (search_labs): Проходит по всем L лабораторным работам и проверяет подстроку в полях и тегах. Сложность по времени: O(L * T), где T — число тегов; по памяти: O(K) для найденных элементов.
2) Формирование рейтинга (top_students): Для каждого из S студентов суммирует лучший балл по L работам, сортирует по убыванию балла и группирует лидеров с одинаковым результатом. Сложность по времени: O(S * L + S log S); по памяти: O(S).

## Схема ссылок текущего состояния и снимка
```mermaid
flowchart LR
    Service --> CourseCurrent["Текущий Course"]
    Service --> SnapStack["_snapshots (deepcopy)"]
    Service --> UndoStack["_undo_stack (deepcopy)"]
    CourseCurrent --> DictS1["students dict"]
    SnapStack --> CourseSnap["Копия Course"]
    CourseSnap --> DictS2["независимый students dict"]
```

Использование copy.deepcopy гарантирует, что изменение текущего объекта Course не затрагивает сохранённые снимки и стек отмены.

## Сравнение памяти списка и генератора
 - Построение отчёта списком (list(...)) сразу выделяет память под все строки результата в одном списке (O(N)).
 - Генератор (yield) возвращает элементы по одному по мере итерации (O(1) на текущий элемент), что снижает пиковое потребление памяти при больших объёмах данных.

## Иерархия исключений
```mermaid
flowchart TD
    Exception --> CourseTrackerError
    CourseTrackerError --> ValidationError
    CourseTrackerError --> DuplicateError
    CourseTrackerError --> NotFoundError
    CourseTrackerError --> StateError
```

## Атомарное сохранение и транзакция
 - Запись в файл через atomic_write создаёт временный файл в той же директории и заменяет целевой через os.replace, защищая файл от частичной записи при сбое.
 - Изменяющие методы в CourseService кладут копию состояния в _undo_stack и удаляют её при ошибке до завершения операции.

## Таблица тестовых сценариев
| № | Сценарий | Ожидаемый результат |
|---|----------|---------------------|
| 1 | Создание корректного Student | Объект создан, поля заполнены, is_active=True |
| 2 | Пустой/пробельный ID или имя студента | Выбрасывается ValidationError |
| 3 | Повторная регистрация ID студента | Выбрасывается DuplicateError |
| 4 | Создание корректной Laboratory | Объект создан, теги нормализованы |
| 5 | Балл попытки вне [0, max_score] | Выбрасывается ValidationError |
| 6 | Несколько попыток по одной работе | Корректный номер попытки, расчёт лучшего результата |
| 7 | Средний балл студента | Совпадает со средним по всем его попыткам |
| 8 | Несданные работы и рейтинг с ничьей | Возвращаются несданные лабы и список лидеров |

## Два найденных и исправленных дефекта
1) Остаток записи в _undo_stack при ошибке валидации: если операция падала после _push_undo(), в стеке оставался лишний шаг; добавлен pop() в блоке обработки ошибки.
2) Ненормализованные теги при загрузке из JSON: при восстановлении Laboratory.from_dict теги приведены к set и очищены через _normalize_tags.

## Вывод
В проекте объединены базовые типы и коллекции Python, ООП и датаклассы, пользовательские исключения, итераторы/генераторы, работа с JSON/CSV, декоратор и контекстный менеджер, логирование, модульные тесты и анализ памяти.
