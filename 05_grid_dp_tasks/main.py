"""Демонстрационная программа задания «Задачи 2 и 3: динамика по клеточному полю».

Запуск:  python main.py

Сценарий:
    1. задача 2 - подсчёт числа путей на нескольких полях (динамика, обратная
       заливка, мемоизация, комбинаторная формула, эталонный перебор);
    2. задача 2 - восстановление одного конкретного маршрута по таблице предков;
    3. задача 2 - большие поля с ограничением ответа по модулю;
    4. задача 3 - минимальный вес маршрута на поле с числами (вправо, вниз,
       по диагонали) и восстановление маршрута;
    5. задача 3 - сравнение вариантов учёта стартовой и конечной клеток и
       сверка с эталонным перебором;
    6. сводка по сложности алгоритмов.
"""

from __future__ import annotations

import sys

from task2_paths import (
    MOD_DEFAULT,
    build_dp_table,
    count_paths_bottom_up,
    count_paths_bruteforce,
    count_paths_dp,
    count_paths_formula,
    count_paths_memo,
    format_path,
    restore_one_path,
)
from task3_min_path import (
    build_cost_table,
    format_path as format_route,
    min_path_cost,
    min_path_cost_bruteforce,
    min_path_cost_memo,
    path_weight,
    restore_min_path,
)

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")


def title(text: str) -> None:
    """Печать заголовка раздела."""
    print()
    print("=" * 78)
    print(text)
    print("=" * 78)


def print_int_table(caption: str, table: list[list[int]]) -> None:
    """Печать таблицы целых чисел с выравниванием по столбцам."""
    print(f"  {caption}")
    if not table or not table[0]:
        print("    (таблица пустая)")
        return
    width = max(len(str(row[0])) for row in table)
    for i, row in enumerate(table):
        cells = " ".join(f"{value:>{width}d}" for value in row)
        print(f"    i={i}: {cells}")


def print_grid(grid: list[list[int]]) -> None:
    """Печать поля с числами."""
    width = max(len(str(value)) for row in grid for value in row)
    for i, row in enumerate(grid):
        cells = " ".join(f"{value:>{width}d}" for value in row)
        print(f"    i={i}: {cells}")


# ------------------------------------------------------------------ задача 2
def task2_examples() -> None:
    """Задача 2: число путей на нескольких полях."""
    title("1. ЗАДАЧА 2. ЧИСЛО ПУТЕЙ (ШАГИ ВПРАВО И ВНИЗ)")
    print("  Поле n*m, старт (0,0), финиш (n-1,m-1). Нужно посчитать число путей.")

    examples = [(1, 1), (1, 5), (4, 1), (3, 3), (4, 6), (5, 5)]
    for n, m in examples:
        table = build_dp_table(n, m)
        by_dp = count_paths_dp(n, m)
        by_bottom_up = count_paths_bottom_up(n, m)
        by_memo = count_paths_memo(n, m)
        by_formula = count_paths_formula(n, m)
        by_brute = count_paths_bruteforce(n, m)

        print()
        print(f"  Поле {n}x{m}:")
        print_int_table("Таблица dp[i][j] (число путей в клетку):", table)
        print(f"    динамика dp[n-1][m-1]      : {by_dp}")
        print(f"    обратная заливка снизу вверх: {by_bottom_up}")
        print(f"    рекурсия с мемоизацией     : {by_memo}")
        print(f"    формула C({n}+{m}-2, {n}-1)     : {by_formula}")
        print(f"    полный перебор (эталон)    : {by_brute}")
        agree = by_dp == by_bottom_up == by_memo == by_formula == by_brute
        print(f"    все способы совпали        : {'да' if agree else 'НЕТ'}")


def task2_restore() -> None:
    """Задача 2: восстановление конкретного маршрута по таблице предков."""
    title("2. ЗАДАЧА 2. ВОССТАНОВЛЕНИЕ КОНКРЕТНОГО МАРШРУТА")
    for n, m in ((4, 5), (5, 4), (3, 6)):
        table = build_dp_table(n, m)
        route = restore_one_path(n, m)
        print()
        print(f"  Поле {n}x{m}, всего путей: {count_paths_dp(n, m)}")
        print_int_table("Таблица dp[i][j]:", table)
        print(f"    один из маршрутов: {format_path(route)}")
        print(f"    длина маршрута (в клетках): {len(route)}")
        print(f"    маршрут согласуется с таблицей: "
              f"{'да' if route[0] == (0, 0) and route[-1] == (n - 1, m - 1) else 'НЕТ'}")


def task2_modulo() -> None:
    """Задача 2: большие поля с ограничением ответа по модулю."""
    title("3. ЗАДАЧА 2. БОЛЬШИЕ ПОЛЯ И ОГРАНИЧЕНИЕ ПО МОДУЛЮ")
    print(f"  Модуль: {MOD_DEFAULT}.")
    print("  Точное число путей для таких полей содержит сотни цифр, поэтому")
    print("  храним только остатки по модулю (сложность остаётся O(n*m)).")
    for n, m in ((1000, 1000), (500, 800), (97, 101)):
        by_dp = count_paths_dp(n, m, mod=MOD_DEFAULT)
        by_formula = count_paths_formula(n, m) % MOD_DEFAULT
        print()
        print(f"  Поле {n}x{m}:")
        print(f"    dp по модулю                : {by_dp}")
        print(f"    формула C(n+m-2, n-1) % mod : {by_formula}")
        print(f"    совпадение                 : {'да' if by_dp == by_formula else 'НЕТ'}")

    # Рекурсивный вариант проверяем на поле меньшего размера: глубина рекурсии
    # в мемоизированной версии равна n + m и не должна превышать предел стека.
    n, m = 400, 400
    by_dp = count_paths_dp(n, m, mod=MOD_DEFAULT)
    by_memo = count_paths_memo(n, m, mod=MOD_DEFAULT)
    by_formula = count_paths_formula(n, m) % MOD_DEFAULT
    print()
    print(f"  Поле {n}x{m} (проверка рекурсивного варианта, глубина рекурсии {n + m}):")
    print(f"    dp по модулю                : {by_dp}")
    print(f"    рекурсия с мемоизацией      : {by_memo}")
    print(f"    формула C(n+m-2, n-1) % mod : {by_formula}")
    print(f"    совпадение                  : "
          f"{'да' if by_dp == by_memo == by_formula else 'НЕТ'}")


# ------------------------------------------------------------------ задача 3
FIELD_EXAMPLE = [
    [4, 7, 3, 9, 2],
    [6, 5, 1, 8, 4],
    [3, 2, 9, 2, 7],
    [8, 1, 4, 6, 5],
    [5, 9, 2, 3, 1],
]

FIELD_SMALL = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9],
]


def task3_example() -> None:
    """Задача 3: минимальный вес маршрута и его восстановление."""
    title("4. ЗАДАЧА 3. МАРШРУТ МИНИМАЛЬНОГО ВЕСА (ВПРАВО, ВНИЗ, ПО ДИАГОНАЛИ)")
    grid = FIELD_EXAMPLE
    n = len(grid)
    m = len(grid[0])
    print(f"  Поле {n}x{m} с натуральными числами:")
    print_grid(grid)

    cost = build_cost_table(grid)
    print()
    print_int_table("Таблица динамики cost[i][j] (минимальный вес до клетки):", cost)

    total = min_path_cost(grid)
    route, route_weight = restore_min_path(grid)
    print()
    print(f"    минимальный вес маршрута      : {total}")
    print(f"    маршрут                      : {format_route(route)}")
    print(f"    значений в маршруте          : "
          f"{' -> '.join(str(grid[i][j]) for i, j in route)}")
    print(f"    сумма значений маршрута      : {path_weight(grid, route)}")
    print(f"    вес восстановленного маршрута: {route_weight}")
    print(f"    маршрут ведёт из (0,0) в ({n-1},{m-1}) и его вес равен "
          f"значению динамики: "
          f"{'да' if route_weight == total == cost[n - 1][m - 1] else 'НЕТ'}")

    by_memo = min_path_cost_memo(grid)
    by_brute = min_path_cost_bruteforce(grid)
    print(f"    рекурсия с мемоизацией       : {by_memo}")
    print(f"    полный перебор (эталон)      : {by_brute}")
    print(f"    все способы совпали          : "
          f"{'да' if by_memo == by_brute == total else 'НЕТ'}")


def task3_endpoints() -> None:
    """Задача 3: сравнение вариантов учёта стартовой и конечной клеток."""
    title("5. ЗАДАЧА 3. ОПЦИЯ include_endpoints (УЧЁТ КРАЙНИХ КЛЕТОК)")
    grid = FIELD_EXAMPLE
    with_endpoints = min_path_cost(grid, include_endpoints=True)
    without_endpoints = min_path_cost(grid, include_endpoints=False)
    start_value = grid[0][0]
    end_value = grid[-1][-1]

    print("  По условию задачи в вес маршрута входят значения ВСЕХ посещённых")
    print("  клеток, в том числе стартовой и конечной.")
    print()
    print(f"    вес со стартовой и конечной клетками : {with_endpoints}")
    print(f"    вес без стартовой и конечной клеток  : {without_endpoints}")
    print(f"    значение стартовой клетки           : {start_value}")
    print(f"    значение конечной клетки            : {end_value}")
    print(f"    разность равна start + end          : "
          f"{'да' if with_endpoints - without_endpoints == start_value + end_value else 'НЕТ'}")
    print(f"    маршрут минимального веса тот же    : "
          f"{'да' if restore_min_path(grid, True)[0] == restore_min_path(grid, False)[0] else 'НЕТ'}")

    print()
    print("  Сверка с эталонным перебором на маленьком поле:")
    print_grid(FIELD_SMALL)
    brute_all = min_path_cost_bruteforce(FIELD_SMALL, include_endpoints=True)
    brute_no_end = min_path_cost_bruteforce(FIELD_SMALL, include_endpoints=False)
    dp_all = min_path_cost(FIELD_SMALL, include_endpoints=True)
    dp_no_end = min_path_cost(FIELD_SMALL, include_endpoints=False)
    print(f"    перебор (со всеми клетками) : {brute_all}, динамика : {dp_all}")
    print(f"    перебор (без крайних)       : {brute_no_end}, динамика : {dp_no_end}")
    print(f"    совпадение                  : "
          f"{'да' if brute_all == dp_all and brute_no_end == dp_no_end else 'НЕТ'}")


# ------------------------------------------------------------- сводка сложности
def complexity_summary() -> None:
    """Сводная таблица сложностей."""
    title("6. СВОДКА ПО СЛОЖНОСТИ АЛГОРИТМОВ")
    rows = [
        ("Задача 2: динамика (таблица dp)", "O(n * m)", "O(n * m) - таблица"),
        ("Задача 2: обратная заливка снизу вверх", "O(n * m)", "O(n * m) - таблица"),
        ("Задача 2: рекурсия с мемоизацией", "O(n * m)", "O(n * m) + стек O(n + m)"),
        ("Задача 2: полный перебор", "O(C(n+m-2, n-1))", "O(n + m) - стек"),
        ("Задача 2: формула C(n+m-2, n-1)", "O(min(n, m))", "O(1)"),
        ("Задача 2: восстановление пути", "O(n + m)", "O(n * m) - таблица"),
        ("Задача 3: динамика (таблица cost)", "O(n * m)", "O(n * m) - таблица"),
        ("Задача 3: рекурсия с мемоизацией", "O(n * m)", "O(n * m) + стек O(n + m)"),
        ("Задача 3: восстановление маршрута", "O(n + m)", "O(n * m) - таблица"),
        ("Задача 3: полный перебор маршрутов", "O(D(n-1, m-1))", "O(n + m) - стек"),
    ]
    print(f"    {'Алгоритм':<40}{'Время':<26}Память")
    print(f"    {'-' * 40}{'-' * 26}{'-' * 24}")
    for name, time, memory in rows:
        print(f"    {name:<40}{time:<26}{memory}")
    print()
    print("    D(n-1, m-1) - число маршрутов с диагональю (число Деллани).")
    print("    При n = m = 1000 таблица содержит 10^6 ячеек - это допустимо,")
    print("    тогда как перебор всех путей (число Деллани порядка 3^n) недопустим.")


def main() -> None:
    """Точка входа."""
    task2_examples()
    task2_restore()
    task2_modulo()
    task3_example()
    task3_endpoints()
    complexity_summary()

    title("ГОТОВО")
    print("    Обе задачи решены методом динамического программирования;")
    print("    результаты динамики, мемоизации, комбинаторной формулы и")
    print("    эталонного перебора совпадают.")


if __name__ == "__main__":
    main()
