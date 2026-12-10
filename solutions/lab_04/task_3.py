import tracemalloc
from collections import deque
from typing import Iterable, Iterator, TypeVar

T = TypeVar("T")


def read_measurements(lines):
    """Преобразует непустые строки в вещественные числа."""
    for line in lines:
        stripped = line.strip()
        if stripped:
            yield float(stripped)


def filter_range(values, minimum: float, maximum: float):
    """Пропускает только значения из закрытого диапазона."""
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values, window_size: int):
    """Выдает скользящее среднее для заданного размера окна."""
    if window_size <= 0:
        raise ValueError("Размер окна должен быть больше нуля")
    window = deque(maxlen=window_size)
    for value in values:
        window.append(value)
        if len(window) == window_size:
            yield sum(window) / window_size


def take(n, iterable):
    """Берёт первые n элементов из iterable.
    Если iterable содержит меньше n элементов, выдаёт всё, что есть.
    Не преобразует источник в список."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    count = 0
    for value in iterable:
        if count >= n:
            return
        yield value
        count += 1


def drop(n, iterable):
    """Пропускает первые n элементов, выдаёт остальные.
    Если iterable содержит меньше n элементов, не выдаёт ничего.
    Не преобразует источник в список."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    it = iter(iterable)
    for _ in range(n):
        try:
            next(it)
        except StopIteration:
            return
    for value in it:
        yield value


def batch(iterable, size):
    """Группирует элементы iterable в кортежи фиксированного размера.
    Последний пакет может содержать меньше элементов, если источник
    не кратен size. Не преобразует источник в список."""
    if size <= 0:
        raise ValueError("Размер должен быть положительным")
    current: list[T] = []
    for value in iterable:
        current.append(value)
        if len(current) == size:
            yield tuple(current)
            current = []
    if current:
        yield tuple(current)


if __name__ == "__main__":
    print("=== Конвейер: строки → числа → фильтрация диапазона → скользящее среднее ===")
    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]
    pipeline = moving_average(
        filter_range(
            read_measurements(raw_lines),
            minimum=10.0,
            maximum=15.0
        ),
        window_size=2
    )
    print("Первые два значения через next():")
    val1 = next(pipeline)
    print(f"1-й next() -> {val1}")
    val2 = next(pipeline)
    print(f"2-й next() -> {val2}")
    oth = list(pipeline)
    print(f"Оставшиеся значения: {oth}")
    print("\nПопытка обойти исчерпанный генератор:")
    try:
        next(pipeline)
    except StopIteration:
        print("StopIteration — генератор исчерпан")

    print("\nНовый конвейер (полный обход):")
    pipeline_new = moving_average(
        filter_range(
            read_measurements(raw_lines),
            minimum=10.0,
            maximum=15.0
        ),
        window_size=2
    )
    print(f"list(pipeline_new) -> {list(pipeline_new)}")

    print("\n=== Дополнительные конструкции ===")
    squares_even = [x * x for x in range(1, 21) if x % 2 == 0]
    print(f"Список квадратов четных чисел от 1 до 20: {squares_even}")
    strings = ["hello", "", "world", "hi", "", "python"]
    lengths_set = {len(s) for s in strings if s}
    print(f"Множество длин непустых строк: {lengths_set}")
    squares_dict = {x: x * x for x in range(1, 11)}
    print(f"Словарь число: квадрат для чисел от 1 до 10: {squares_dict}")
    big_sum = sum(x * x for x in range(1, 10000001))
    print(f"Сумма квадратов от 1 до 10^7: {big_sum}")

    print("\n=== Конвейер + универсальные генераторы ===")
    raw_big = (
        f"{10.0 + (i % 5) * 0.5}" if i % 7 != 0 else ""
        for i in range(50)
    )
    processed = moving_average(
        filter_range(
            read_measurements(raw_big),
            minimum=10.0,
            maximum=15.0
        ),
        window_size=2
    )
    packaged = batch(
        take(
            12,
            drop(5, processed)
        ),
        size=4
    )
    print("Пакеты обработанных значений:")
    for idx, pkg in enumerate(packaged, start=1):
        print(f"пакет {idx}: {pkg}")

    print("\n=== Сравнение пиковой памяти ===")
    n = 100000


    def source_gen(n):
        for i in range(n):
            yield str(i)


    def run_lazy(n):
        pipeline = moving_average(
            filter_range(
                read_measurements(source_gen(n)),
                minimum=10.0,
                maximum=float(n)
            ),
            window_size=2
        )
        return list(batch(take(100, drop(10, pipeline)), size=10))

    tracemalloc.start()
    result_lazy = run_lazy(n)
    current_lazy, peak_lazy = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("Ленивый конвейер:")
    print(f"Пиковая память: {peak_lazy / 1024:.2f} КБ")

    def run_eager(n):
        lines_list = list(source_gen(n))
        nums_list = [float(s) for s in lines_list if s.strip()]
        filtered = [v for v in nums_list if 10.0 <= v <= float(n)]
        avg_list: list[float] = []
        window: deque[float] = deque(maxlen=2)
        for v in filtered:
            window.append(v)
            if len(window) == 2:
                avg_list.append(sum(window) / 2)
        taken = avg_list[10:110]
        return [tuple(taken[i:i+10]) for i in range(0, len(taken), 10)]

    tracemalloc.start()
    result_eager = run_eager(n)
    current_eager, peak_eager = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("Список на каждом этапе:")
    print(f"Пиковая память: {peak_eager / 1024:.2f} КБ")
    ratio = peak_eager / peak_lazy
    print(f"Ленивый конвейер использует в {ratio:.1f} раз меньше памяти")
