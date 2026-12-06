# Цель работы 
  Понять механизмы, лежащие в основе цикла for, научиться создавать ленивые последовательности и проектировать собственные типы, поддерживающие стандартные протоколы Python.

# Задание 1
Вызов четвёртого next()

<img width="934" height="290" alt="image" src="https://github.com/user-attachments/assets/675385a3-ec2e-42c4-bd2a-6d31fc5a959d" />


### Функция consume() и повторный проход:

<img width="597" height="642" alt="image" src="https://github.com/user-attachments/assets/79eeb25f-96a6-4672-976b-e66cbc77fd1a" />

Результаты отличаются, потому что список является итерируемым объектом, соответственно при каждом обходе создаётся новый итератор. Итератор же хранит текущую позицию элемента, после исчерпания всех элементов он остаётся исчерпан и не перезапускается при следующем проходе, поэтому второй запуск даёт пустой список. 

### Практическое расширение
<img width="828" height="424" alt="image" src="https://github.com/user-attachments/assets/095ca8a4-6f20-4823-bd78-6f6cbc6e8a50" />


### Вопросы для анализа
1) Что должен возвращать iter() для итерируемого объекта?

    Объект-итератор, который поддерживает метод next

2) Что должен делать next() после исчерпания данных?

   Вызывать StopIteration.
3) Почему итератор обычно возвращает себя при вызове iter(iterator)?

   Потому что итератор сам является iterable. Благодаря этому итератор можно подставить туда, где ожидается iterable и вызов iter() не сбрасывает состояние.

# Задание 2
<img width="460" height="408" alt="image" src="https://github.com/user-attachments/assets/afb903c1-1b72-4e41-885b-c46df49f8038" />

### Практическое расширение
<img width="635" height="114" alt="image" src="https://github.com/user-attachments/assets/de5f27c1-2b52-4e2d-82fc-395dd18737e7" />

### Вопросы для анализа
1) Почему состояние обхода лучше хранить в отдельном объекте?

   Благодаря этому можно повторять обход многократно и иметь несколько независимых итераторов.
2) Что произойдет, если __iter__() всегда будет возвращать один и тот же изменяемый итератор?

   Не получится повторять обход, так как итератор будет исчерпан при первом.
3) Сколько памяти относительно числа элементов требует StepRange?

   O(1), так как StepRange хранит только три целых числа.

# Задание 3
<img width="1154" height="475" alt="image" src="https://github.com/user-attachments/assets/9aa361b9-02d7-456f-8d89-5abbd778bf13" />

Включение вычисляется сразу, поэтому использует O(n) времени и O(n) памяти (хранит все элементы). Генераторное выражение вычисляет по одному элементу за раз, поэтому использует O(n) времени суммарно и O(1) памяти (хранит только текущее состояние).

### Практическое расширение
<img width="641" height="358" alt="image" src="https://github.com/user-attachments/assets/55fd39f4-abe4-49dc-bcd0-02a6424ba5db" />

# Задание 4
<img width="1770" height="671" alt="image" src="https://github.com/user-attachments/assets/37c73edf-f043-4126-8e53-285df18058a3" />
<img width="623" height="669" alt="image" src="https://github.com/user-attachments/assets/e8506f34-da12-4f25-bfd5-76c749db0728" />

### Анализ архитектуры
```mermaid
classDiagram
    class Submission {
        +str student_id
        +str laboratory_id
        +int attempt
        +float score
        +str comment
        +__post_init__()
        +__eq__(other) bool
        +__lt__(other) bool
    }

    class Student {
        -str student_id
        -str name
        -list[Submission] _submissions
        +__init__(student_id, name)
        +from_full_name(student_id, full_name) Student
        +is_valid_student_id(student_id) bool
        +add_submission(submission)
        +submissions tuple
        +average_score float
        +best_score(laboratory_id) float
        +__len__() int
        +__iter__() Iterator
        +__repr__() str
        +__str__() str
    }

    class Course {
        -str course_id
        -str title
        -dict[str, Student] _students
        +__init__(course_id, title)
        +add_student(student)
        +get_student(student_id) Student
        +submit(submission)
        +top_students(limit) list
        +__contains__(student_id) bool
        +__len__() int
        +__iter__() Iterator
    }

    Student "1" *-- "0..*" Submission : композиция (владеет списком)
    Course "1" *-- "0..*" Student : композиция (владеет словарём)
```

Наследование между `Student` и `Submission` некорректно, потому что это разные сущности, одна сдача не может представлять всего студента.

Инварианты, которые защищает каждый класс:
 - **Submission**: student_id и laboratory_id непустые, attempt > 0, 0 <= score <= 100
 - **Student**: student_id, name непустое, _submissions не изменяется снаружи, принадлежность сдачи
 - **Course**: course_id и title непустые, нет дубликатов студентов, сдача добавляется нужному студенту

Работа стандартный функций:

<img width="1756" height="208" alt="image" src="https://github.com/user-attachments/assets/943b3a50-7391-4c2f-85de-95b77f0105fb" />

# Задание 5
<img width="964" height="719" alt="image" src="https://github.com/user-attachments/assets/405f296c-7c6c-4d36-8046-d4bb221324ee" />
<img width="967" height="784" alt="image" src="https://github.com/user-attachments/assets/afc2c7ba-eda9-4e7f-8577-4dbeaf9f060d" />
<img width="972" height="744" alt="image" src="https://github.com/user-attachments/assets/ac91b4fc-dfbd-4d1b-be19-a87c1c8830f3" />
<img width="964" height="742" alt="image" src="https://github.com/user-attachments/assets/a150e982-665c-4b35-869c-4dda251ebfb9" />
<img width="930" height="743" alt="image" src="https://github.com/user-attachments/assets/8ae4fc13-6755-40a1-9667-c1d772931957" />
<img width="886" height="782" alt="image" src="https://github.com/user-attachments/assets/747c9216-b70f-4455-b834-a4b6e7aae18a" />
<img width="1758" height="79" alt="image" src="https://github.com/user-attachments/assets/d19f5272-dc4d-4f75-b9d3-1eded5452f1f" />

- **Наследование:** использовано в реализации SubmissionEvent, AttendanceEvent, CommentEvent потому что это всё различные события, у них одинаковый контракт describe() и базовый класс Event
- **Композиция:** использована в например в классе CourseJournal, у которого есть компонент list[Event] _events.
- **Протоколы Python:** использованы например при реализации ScoreView, потому что нужен общий интерфейс без жёсткой иерархии.

### Практическое расширение
<img width="1028" height="696" alt="image" src="https://github.com/user-attachments/assets/ed9838bf-c425-403e-a8ae-9f23ee015db9" />

### Итоговый вывод
Python Data Model — это контракт между объектами и языком. Реализуя специальные методы, мы говорим Python: «мой объект ведёт себя как список» (__iter__, __len__, __getitem__), «как число» (__add__, __lt__), «как строка» (__str__, __repr__).

Встроенные операции (len(), for, in, [], print()) — это вызовы методов, которые мы можем реализовать сами. Это делает Python мощным инструментом для создания domain-specific языков: пользовательские классы становятся неотличимы от встроенных типов.

