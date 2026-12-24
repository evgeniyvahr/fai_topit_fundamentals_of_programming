# CourseTracker

Консольное приложение для управления учебным курсом, студентами, лабораторными работами, попытками сдачи и статистикой.

## Требования к Python
- Python 3.10 или новее (используется `match/case` и аннотации типов).

## Создание виртуального окружения и установка зависимостей
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install pytest
```

## Запуск приложения
```bash
python -m course_tracker
```

## Запуск тестов
```bash
python -m pytest -v
```

## Список команд
| Команда | Назначение |
|:---|:---|
| `help` | Справка по командам |
| `exit` |Сохранить состояние и выйти|
| `student add <id> "<full_name>" <group>` | зарегистрировать студента |
| `student list [id\name\group]` |список студентов с сортировкой|
| `student show <id>` |карточка студента|
| `student deactivate <id> / student activate <id>` |смена активности|
| `student search <query>` |поиск студента (без учёта регистра)|
| `lab add <id> "<title>" <max_score> <deadline> <tags>` |создать лабораторную работу|
| `lab list / lab show <id> / lab search <query>` |просмотр и поиск работ|
| `submit <student_id> <lab_id> <score> "<comment>"` |зарегистрировать попытку|
| `submission accept <student_id> <lab_id> <attempt>` |принять попытку|
| `submission reject <student_id> <lab_id> <attempt> "<comment>"` |отклонить попытку|
| `history <student_id>` |история попыток студента|
| `report student <student_id> / report group / report lab <lab_id> / report missing` |отчёты|
| `top <n>` |рейтинг студентов|
| `import students <path> / import submissions <path>` |импорт из CSV|
| `export json <path> / export csv <path>` |экспорт данных|
| `save` |сохранить состояние|
| `snapshot create / snapshot restore / undo` |снимки и отмена действий|
| `memory / memory profile` |анализ памяти|

## Форматы JSON и CSV
### JSON
```json
{
  "title": "CourseTracker",
  "students": [
    {
      "student_id": "s001",
      "full_name": "Анна Смирнова",
      "group": "P3120",
      "registered_at": "2026-12-21T10:00:00",
      "is_active": true
    }
  ],
  "labs": [
    {
      "lab_id": "lab_01",
      "title": "Базовые типы",
      "description": "",
      "max_score": 100.0,
      "deadline": "2026-10-15",
      "tags": [
        "python",
        "types"
      ]
    }
  ],
  "submissions": [
    {
      "student_id": "s001",
      "lab_id": "lab_01",
      "attempt_number": 1,
      "score": 87.5,
      "submitted_at": "2026-12-21T10:05:00",
      "comment": "Первая попытка",
      "status": "submitted",
      "max_score": 100.0
    }
  ]
}
```
### CSV
#### Импорт студентов
```csv
student_id,full_name,group
s001,Анна Смирнова,P3120
```
#### Импорт попыток
```csv
student_id,lab_id,score,comment
s001,lab_01,87.5,Первая попытка
```
#### Экспорт попыток
```csv
student_id,lab_id,attempt_number,score,status,submitted_at,comment
s001,lab_01,1,87.5,submitted,2026-12-21T10:05:00,Первая попытка
```

## Архитектура проекта
```text
course_tracker/
├── __init__.py
├── __main__.py
├── cli.py
├── exceptions.py
├── models.py
├── services.py
├── storage.py
└── utils.py
tests/
├── test_models.py
└── test_services.py
```

## Известные ограничения
Хранение данных осуществляется в локальных файлах (JSON/CSV) без внешней базы данных.
