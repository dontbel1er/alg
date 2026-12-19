"""Сравнение двух подходов к решению задач динамического программирования.

Для каждой задачи на одинаковых входных данных запускаются оба подхода:
    * рекурсия с мемоизацией (модуль memoization);
    * итеративная динамика снизу вверх (модуль tabulation).

Измеряется время (time.perf_counter) и число вызовов, вычисленных подзадач и
сравнений. Результаты подходов обязаны совпадать - это проверяется assert.

Запуск:  python compare.py
"""

from __future__ import annotations

import random
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable

import memoization
import tabulation
from dp_common import DPStats

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Число повторов каждого замера: в таблице берётся минимальное время.
REPEATS = 5
REPEATS_HEAVY = 3


@dataclass
class Measurement:
    """Результат одного замера.

    Атрибуты:
        task:        название задачи;
        approach:    «мемоизация» или «итерация»;
        result:      полученное значение;
        seconds:     лучшее время из повторов, секунды;
        calls:       число вызовов рекурсивной функции (0 у итерации);
        hits:        число попаданий в кэш (0 у итерации);
        states:      число вычисленных подзадач (ячеек таблицы);
        comparisons: число сравнений в переходах.
    """

    task: str
    approach: str
    result: Any
    seconds: float
    calls: int
    hits: int
    states: int
    comparisons: int

    @property
    def micros(self) -> float:
        """Время в микросекундах (удобнее для чтения)."""
        return self.seconds * 1_000_000


def measure_memo(
    task: str,
    fn: Callable[..., Any],
    call: Callable[[], Any],
    repeats: int = REPEATS,
) -> Measurement:
    """Измерить рекурсивную реализацию с мемоизацией.

    Перед каждым повтором кэш очищается: иначе второй повтор измерял бы
    обращение к готовому кэшу, а не само вычисление.
    """
    best = float("inf")
    result: Any = None
    for _ in range(repeats):
        fn.reset()
        start = time.perf_counter()
        result = call()
        elapsed = time.perf_counter() - start
        if elapsed < best:
            best = elapsed
    stats: DPStats = fn.stats
    return Measurement(task, "мемоизация", result, best, stats.calls, stats.hits, stats.misses, stats.comparisons)


def measure_tab(
    task: str,
    call: Callable[[], Any],
    stats: DPStats,
    repeats: int = REPEATS,
) -> Measurement:
    """Измерить итеративную реализацию (счётчики обнуляются перед замером)."""
    best = float("inf")
    result: Any = None
    for _ in range(repeats):
        stats.reset()
        start = time.perf_counter()
        result = call()
        elapsed = time.perf_counter() - start
        if elapsed < best:
            best = elapsed
    return Measurement(task, "итерация", result, best, 0, 0, stats.misses, stats.comparisons)


def compare_task(
    task: str,
    memo_fn: Callable[..., Any],
    memo_call: Callable[[], Any],
    tab_call: Callable[[DPStats], Any],
    repeats: int = REPEATS,
) -> tuple[Measurement, Measurement]:
    """Замерить оба подхода для одной задачи и проверить совпадение результатов."""
    memo_row = measure_memo(task, memo_fn, memo_call, repeats)
    stats = DPStats()
    tab_row = measure_tab(task, lambda: tab_call(stats), stats, repeats)
    assert memo_row.result == tab_row.result, (
        f"Результаты подходов не совпали в задаче «{task}»: "
        f"мемоизация = {memo_row.result}, итерация = {tab_row.result}"
    )
    return memo_row, tab_row


def print_table(rows: list[Measurement]) -> None:
    """Напечатать сравнительную таблицу замеров."""
    print()
    print(
        f"{'Задача':<44}{'Подход':<12}{'Результат':>22}{'Время, мкс':>13}"
        f"{'Вызовы':>9}{'Из кэша':>9}{'Подзадач':>10}{'Сравнений':>11}"
    )
    print("-" * 130)
    for row in rows:
        result = str(row.result)
        if len(result) > 22:
            result = result[:19] + "..."
        print(
            f"{row.task:<44}{row.approach:<12}{result:>22}{row.micros:>13.2f}"
            f"{row.calls:>9}{row.hits:>9}{row.states:>10}{row.comparisons:>11}"
        )
    print("-" * 130)


def build_data() -> dict[str, Any]:
    """Подготовить одинаковые входные данные для обоих подходов."""
    rng = random.Random(2026)
    letters = "АБВГДЕЖЗИКЛМНОПРСТУФ"
    text_a = "".join(rng.choice(letters) for _ in range(60))
    text_b = "".join(rng.choice(letters) for _ in range(60))
    weights = [3, 5, 7, 2, 9, 4, 6, 8, 1, 10, 2, 7]
    values = [12, 20, 35, 7, 48, 14, 22, 33, 4, 55, 5, 21]
    coins = [(1, 1), (3, 2), (4, 3), (5, 6), (7, 8)]
    denominations = [1, 3, 4, 5]
    lis_small = [10, 9, 2, 5, 3, 7, 101, 18, 4, 6, 8, 12]
    lis_big = [rng.randint(1, 1000) for _ in range(1500)]
    return {
        "fib_n": 35,
        "fib_fast_n": 1000,
        "lcs_classic": ("ABCBDAB", "BDCABA"),
        "lcs_long": (text_a, text_b),
        "lev_classic": ("kitten", "sitting"),
        "lev_long": (text_a, text_b),
        "knapsack": (weights, values, 40),
        "coins": (coins, 60),
        "denominations": (denominations, 60),
        "lis_small": lis_small,
        "lis_big": lis_big,
        "palindrome_text": "аббадедеаббадеде",
    }


def run_comparison() -> list[Measurement]:
    """Выполнить все замеры и вернуть строки таблицы."""
    data = build_data()
    rows: list[Measurement] = []

    print("=" * 126)
    print("СРАВНЕНИЕ ПОДХОДОВ: РЕКУРСИЯ С МЕМОИЗАЦИЕЙ И ИТЕРАТИВНАЯ ДИНАМИКА")
    print("=" * 126)
    print(f"Повторов каждого замера: {REPEATS} (для тяжёлых задач - {REPEATS_HEAVY}); в таблице - минимальное время.")

    # --- задача 1: числа Фибоначчи -----------------------------------------
    n = data["fib_n"]
    print(f"\n[1] Числа Фибоначчи F({n}): рекурсия с мемоизацией против таблицы.")
    rows.extend(
        compare_task(
            f"Фибоначчи F({n})",
            memoization.fib_memo,
            lambda: memoization.fib_memo(n),
            lambda stats: tabulation.fib_tab(n, stats),
        )
    )

    fast_n = data["fib_fast_n"]
    print(f"[1б] Быстрое удвоение F({fast_n}): рекурсия с делением пополам против возведения матрицы.")
    rows.extend(
        compare_task(
            f"Фибоначчи F({fast_n}): удвоение / матрица",
            memoization.fib_fast_memo,
            lambda: memoization.fib_fast_memo(fast_n),
            lambda stats: tabulation.fib_matrix_tab(fast_n, stats),
        )
    )

    # --- задача 2: НОП ------------------------------------------------------
    a1, b1 = data["lcs_classic"]
    print(f"[2] НОП: '{a1}' и '{b1}' (классический пример).")
    rows.extend(
        compare_task(
            "НОП: ABCBDAB / BDCABA",
            memoization.lcs_length_memo,
            lambda: memoization.lcs_length_memo(a1, b1),
            lambda stats: tabulation.lcs_length_tab(a1, b1, stats),
        )
    )

    a2, b2 = data["lcs_long"]
    print(f"[2б] НОП: две строки длиной {len(a2)} - замер на данных покрупнее.")
    rows.extend(
        compare_task(
            "НОП: строки по 60 символов",
            memoization.lcs_length_memo,
            lambda: memoization.lcs_length_memo(a2, b2),
            lambda stats: tabulation.lcs_length_tab(a2, b2, stats),
        )
    )

    # --- задача 3: редакционное расстояние ---------------------------------
    c1, d1 = data["lev_classic"]
    print(f"[3] Редакционное расстояние: '{c1}' -> '{d1}'.")
    rows.extend(
        compare_task(
            "Левенштейн: kitten -> sitting",
            memoization.edit_distance_memo,
            lambda: memoization.edit_distance_memo(c1, d1),
            lambda stats: tabulation.edit_distance_tab(c1, d1, stats),
        )
    )

    c2, d2 = data["lev_long"]
    print(f"[3б] Редакционное расстояние: строки длиной {len(c2)}.")
    rows.extend(
        compare_task(
            "Левенштейн: строки по 60 символов",
            memoization.edit_distance_memo,
            lambda: memoization.edit_distance_memo(c2, d2),
            lambda stats: tabulation.edit_distance_tab(c2, d2, stats),
        )
    )

    # --- задача 4: рюкзак 0/1 ----------------------------------------------
    weights, values, capacity = data["knapsack"]
    print(f"[4] Рюкзак 0/1: {len(weights)} предметов, вместимость {capacity}.")
    rows.extend(
        compare_task(
            f"Рюкзак 0/1: {len(weights)} предметов, ёмкость {capacity}",
            memoization.knapsack_memo,
            lambda: memoization.knapsack_memo(weights, values, capacity),
            lambda stats: tabulation.knapsack_tab(weights, values, capacity, stats),
        )
    )

    # --- задача 5: размен суммы --------------------------------------------
    coins, amount = data["coins"]
    print(f"[5] Размен суммы {amount}: минимум стоимости, номиналы {coins}.")
    rows.extend(
        compare_task(
            f"Размен: минимум стоимости, сумма {amount}",
            memoization.min_cost_change_memo,
            lambda: memoization.min_cost_change_memo(coins, amount),
            lambda stats: tabulation.min_cost_change_tab(coins, amount, stats),
        )
    )

    denominations, amount2 = data["denominations"]
    print(f"[5б] Размен суммы {amount2}: минимум числа монет, номиналы {denominations}.")
    rows.extend(
        compare_task(
            f"Размен: минимум монет, сумма {amount2}",
            memoization.min_coins_count_memo,
            lambda: memoization.min_coins_count_memo(denominations, amount2),
            lambda stats: tabulation.min_coins_count_tab(denominations, amount2, stats),
        )
    )

    # --- задача 6: НВП ------------------------------------------------------
    small = data["lis_small"]
    print(f"[6] НВП: последовательность длиной {len(small)} - два варианта за O(n^2).")
    rows.extend(
        compare_task(
            f"НВП: {len(small)} элементов, O(n^2)",
            memoization.lis_length_memo,
            lambda: memoization.lis_length_memo(small),
            lambda stats: tabulation.lis_length_tab(small, stats),
        )
    )

    big = data["lis_big"]
    print(f"[6б] НВП: последовательность длиной {len(big)} - O(n^2) против O(n log n).")
    # Обе реализации здесь итеративные, поэтому пара собирается вручную.
    task_lis_big = f"НВП: {len(big)} элементов, O(n^2) / O(n log n)"
    stats_slow = DPStats()
    slow_row = measure_tab(
        task_lis_big,
        lambda: tabulation.lis_length_tab(big, stats_slow),
        stats_slow,
        repeats=REPEATS_HEAVY,
    )
    slow_row.approach = "итерация O(n^2)"
    stats_fast = DPStats()
    fast_row = measure_tab(
        task_lis_big,
        lambda: tabulation.lis_length_fast(big, stats_fast),
        stats_fast,
        repeats=REPEATS_HEAVY,
    )
    fast_row.approach = "итерация O(n log n)"
    assert slow_row.result == fast_row.result, "Результаты двух вариантов НВП не совпали"
    rows.extend([slow_row, fast_row])

    # --- задача 7: разбиение на палиндромы ---------------------------------
    text = data["palindrome_text"]
    print(f"[7] Разбиение строки '{text}' ({len(text)} символов) на палиндромы.")
    rows.extend(
        compare_task(
            "Палиндромы: минимум разрезов",
            memoization.min_palindrome_cuts_memo,
            lambda: memoization.min_palindrome_cuts_memo(text),
            lambda stats: tabulation.min_palindrome_cuts_tab(text, stats),
        )
    )

    return rows


def check_results(rows: list[Measurement]) -> int:
    """Проверить, что результаты двух подходов совпадают. Возвращает число пар."""
    pairs = 0
    for index in range(0, len(rows), 2):
        memo_row = rows[index]
        tab_row = rows[index + 1]
        assert memo_row.task == tab_row.task, "Разные задачи в паре замеров"
        assert memo_row.result == tab_row.result, (
            f"Результаты не совпали в задаче «{memo_row.task}»: "
            f"мемоизация = {memo_row.result}, итерация = {tab_row.result}"
        )
        pairs += 1
    return pairs


def main() -> None:
    """Точка входа: выполнить замеры, напечатать таблицу и проверить результаты."""
    rows = run_comparison()
    print_table(rows)
    pairs = check_results(rows)
    print()
    print(f"ИТОГ: результаты обоих подходов совпали во всех {pairs} парах замеров (проверка assert).")
    print(
        "Пояснение: «Вызовы» - число вызовов рекурсивной функции (у итерации рекурсии нет), "
        "«Из кэша» - сколько вызовов обслужено без повторного вычисления, "
        "«Подзадач» - число уникально вычисленных состояний, «Сравнений» - операций сравнения в переходах."
    )


if __name__ == "__main__":
    main()
