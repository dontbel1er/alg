"""Итеративная динамика - подход «снизу вверх» (bottom-up).

Все подзадачи вычисляются в таблице в топологическом порядке: значение
состояния вычисляется только после того, как посчитаны все состояния, от
которых оно зависит. Рекурсия и вызовы функций при этом исчезают, а
время работы и расход памяти становятся предсказуемыми.

Состав модуля повторяет модуль memoization.py:
    * задача 1 - числа Фибоначчи: линейное вычисление и возведение матрицы;
    * задача 2 - наибольшая общая подпоследовательность (НОП);
    * задача 3 - редакционное расстояние (Левенштейн);
    * задача 4 - рюкзак 0/1 с восстановлением выбранных предметов;
    * задача 5 - размен суммы: минимум стоимости и минимум числа монет;
    * задача 6 - наибольшая возрастающая подпоследовательность (НВП);
    * задача 7 - минимальное число разрезов строки на палиндромы.

Функции, время работы которых измеряется, принимают необязательный
параметр stats - объект DPStats, в который записываются счётчики
вычисленных состояний и сравнений.
"""

from __future__ import annotations

from typing import Sequence

from dp_common import INF, DPStats, is_palindrome, record_stats

__all__ = [
    "fib_tab",
    "fib_matrix_tab",
    "lcs_length_tab",
    "lcs_sequence_tab",
    "edit_distance_tab",
    "knapsack_tab",
    "min_cost_change_tab",
    "min_coins_count_tab",
    "coin_change_plan_tab",
    "lis_length_tab",
    "lis_sequence_tab",
    "lis_length_fast",
    "lis_sequence_fast",
    "min_palindrome_cuts_tab",
    "palindrome_partition_tab",
]


# ---------------------------------------------------------------------------
# Задача 1. Числа Фибоначчи
# ---------------------------------------------------------------------------
def fib_tab(n: int, stats: DPStats | None = None) -> int:
    """F(n) снизу вверх: таблица заполняется от меньших индексов к большим.

    Формула: F(0) = 0, F(1) = 1, F(i) = F(i-1) + F(i-2).
    """
    if n < 0:
        raise ValueError("Индекс Фибоначчи не может быть отрицательным")
    if n <= 1:
        return n
    table = [0] * (n + 1)
    table[1] = 1
    for i in range(2, n + 1):
        table[i] = table[i - 1] + table[i - 2]
    record_stats(stats, states=n - 1)
    return table[n]


def _mat_mul(a: list[list[int]], b: list[list[int]]) -> list[list[int]]:
    """Умножение матриц 2 x 2."""
    return [
        [
            a[0][0] * b[0][0] + a[0][1] * b[1][0],
            a[0][0] * b[0][1] + a[0][1] * b[1][1],
        ],
        [
            a[1][0] * b[0][0] + a[1][1] * b[1][0],
            a[1][0] * b[0][1] + a[1][1] * b[1][1],
        ],
    ]


def fib_matrix_tab(n: int, stats: DPStats | None = None) -> int:
    """F(n) возведением матрицы [[1, 1], [1, 0]] в степень n - O(log n) умножений.

    Так как M^n = [[F(n+1), F(n)], [F(n), F(n-1)]], то ответ - элемент (0, 1).
    """
    if n < 0:
        raise ValueError("Индекс Фибоначчи не может быть отрицательным")
    result = [[1, 0], [0, 1]]
    base = [[1, 1], [1, 0]]
    exponent = n
    multiplications = 0
    while exponent > 0:
        if exponent & 1:
            result = _mat_mul(result, base)
            multiplications += 1
        base = _mat_mul(base, base)
        multiplications += 1
        exponent >>= 1
    record_stats(stats, states=multiplications)
    return result[0][1]


# ---------------------------------------------------------------------------
# Задача 2. Наибольшая общая подпоследовательность
# ---------------------------------------------------------------------------
def _lcs_table(a: str, b: str) -> list[list[int]]:
    """Построить таблицу L(i, j) снизу вверх."""
    m = len(a)
    n = len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                table[i][j] = table[i - 1][j - 1] + 1
            else:
                table[i][j] = max(table[i - 1][j], table[i][j - 1])
    return table


def lcs_length_tab(a: str, b: str, stats: DPStats | None = None) -> int:
    """Длина НОП (итеративная динамика)."""
    m = len(a)
    n = len(b)
    table = _lcs_table(a, b)
    record_stats(stats, states=m * n, comparisons=m * n)
    return table[m][n]


def lcs_sequence_tab(a: str, b: str) -> str:
    """Восстановить одну НОП обходом таблицы снизу вверх."""
    if not a or not b:
        return ""
    m = len(a)
    n = len(b)
    table = _lcs_table(a, b)
    parts: list[str] = []
    i, j = m, n
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            parts.append(a[i - 1])
            i -= 1
            j -= 1
        elif table[i - 1][j] >= table[i][j - 1]:
            i -= 1
        else:
            j -= 1
    parts.reverse()
    return "".join(parts)


# ---------------------------------------------------------------------------
# Задача 3. Редакционное расстояние (Левенштейн)
# ---------------------------------------------------------------------------
def edit_distance_tab(a: str, b: str, stats: DPStats | None = None) -> int:
    """Редакционное расстояние Левенштейна (итеративная динамика).

    Формула:
        D(i, j) = D(i-1, j-1),                              если a[i-1] == b[j-1];
        D(i, j) = 1 + min(D(i-1, j), D(i, j-1), D(i-1, j-1)), иначе;
        D(i, 0) = i, D(0, j) = j.
    """
    m = len(a)
    n = len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        table[i][0] = i
    for j in range(n + 1):
        table[0][j] = j
    comparisons = 0
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            comparisons += 1
            if a[i - 1] == b[j - 1]:
                table[i][j] = table[i - 1][j - 1]
            else:
                table[i][j] = 1 + min(
                    table[i - 1][j],  # удаление
                    table[i][j - 1],  # вставка
                    table[i - 1][j - 1],  # замена
                )
    record_stats(stats, states=m * n, comparisons=comparisons)
    return table[m][n]


# ---------------------------------------------------------------------------
# Задача 4. Рюкзак 0/1
# ---------------------------------------------------------------------------
def knapsack_tab(
    weights: Sequence[int],
    values: Sequence[int],
    capacity: int,
    stats: DPStats | None = None,
) -> tuple[int, list[int]]:
    """Рюкзак 0/1 снизу вверх с восстановлением выбранных предметов.

    Returns:
        (максимальная стоимость, список индексов выбранных предметов).
    """
    if len(weights) != len(values):
        raise ValueError("Списки весов и стоимостей должны иметь одинаковую длину")
    if capacity < 0:
        raise ValueError("Вместимость рюкзака не может быть отрицательной")
    n = len(weights)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]
    comparisons = 0
    for i in range(1, n + 1):
        for c in range(1, capacity + 1):
            comparisons += 1
            table[i][c] = table[i - 1][c]
            if weights[i - 1] <= c:
                with_item = table[i - 1][c - weights[i - 1]] + values[i - 1]
                if with_item > table[i][c]:
                    table[i][c] = with_item
    record_stats(stats, states=n * capacity, comparisons=comparisons)

    # Восстановление: из таблицы выбираются предметы, давшие прирост.
    chosen: list[int] = []
    rest = capacity
    for i in range(n, 0, -1):
        if table[i][rest] != table[i - 1][rest]:
            chosen.append(i - 1)
            rest -= weights[i - 1]
    chosen.reverse()
    return table[n][capacity], chosen


# ---------------------------------------------------------------------------
# Задача 5. Размен суммы (неограниченное число монет)
# ---------------------------------------------------------------------------
def min_cost_change_tab(
    coins: Sequence[tuple[int, int]],
    amount: int,
    stats: DPStats | None = None,
) -> int:
    """Минимальная стоимость размена суммы (итеративная динамика).

    Args:
        coins:  пары (номинал, стоимость одной монеты);
        amount: сумма, которую нужно набрать.
    """
    if amount < 0:
        raise ValueError("Сумма не может быть отрицательной")
    pairs = tuple((int(d), int(c)) for d, c in coins)
    best = [INF] * (amount + 1)
    best[0] = 0
    comparisons = 0
    for value in range(1, amount + 1):
        for denomination, cost in pairs:
            if denomination <= value:
                comparisons += 1
                candidate = best[value - denomination] + cost
                if candidate < best[value]:
                    best[value] = candidate
    record_stats(stats, states=amount, comparisons=comparisons)
    return best[amount]


def min_coins_count_tab(
    denominations: Sequence[int],
    amount: int,
    stats: DPStats | None = None,
) -> int:
    """Минимальное число монет для набора суммы (итеративная динамика)."""
    if amount < 0:
        raise ValueError("Сумма не может быть отрицательной")
    values = tuple(int(d) for d in denominations)
    best = [INF] * (amount + 1)
    best[0] = 0
    comparisons = 0
    for value in range(1, amount + 1):
        for denomination in values:
            if denomination <= value:
                comparisons += 1
                candidate = best[value - denomination] + 1
                if candidate < best[value]:
                    best[value] = candidate
    record_stats(stats, states=amount, comparisons=comparisons)
    return best[amount]


def coin_change_plan_tab(denominations: Sequence[int], amount: int) -> list[int]:
    """Восстановить набор монет минимального количества по таблице."""
    if amount <= 0:
        return []
    values = tuple(int(d) for d in denominations)
    best = [INF] * (amount + 1)
    best[0] = 0
    for value in range(1, amount + 1):
        for denomination in values:
            if denomination <= value:
                candidate = best[value - denomination] + 1
                if candidate < best[value]:
                    best[value] = candidate
    plan: list[int] = []
    rest = amount
    while rest > 0:
        if best[rest] >= INF:
            return []
        for denomination in values:
            if denomination <= rest and best[rest - denomination] + 1 == best[rest]:
                plan.append(denomination)
                rest -= denomination
                break
        else:  # pragma: no cover - защита от зацикливания
            return []
    return plan


# ---------------------------------------------------------------------------
# Задача 6. Наибольшая возрастающая подпоследовательность
# ---------------------------------------------------------------------------
def lis_length_tab(seq: Sequence[int], stats: DPStats | None = None) -> int:
    """Длина НВП за O(n^2): для каждого элемента ищем лучший предшественник."""
    n = len(seq)
    if n == 0:
        return 0
    lengths = [1] * n
    comparisons = 0
    for i in range(n):
        for j in range(i):
            comparisons += 1
            if seq[j] < seq[i] and lengths[j] + 1 > lengths[i]:
                lengths[i] = lengths[j] + 1
    record_stats(stats, states=n, comparisons=comparisons)
    return max(lengths)


def lis_sequence_tab(seq: Sequence[int]) -> list[int]:
    """Восстановить одну НВП за O(n^2) с помощью массива предшественников."""
    n = len(seq)
    if n == 0:
        return []
    lengths = [1] * n
    parent = [-1] * n
    for i in range(n):
        for j in range(i):
            if seq[j] < seq[i] and lengths[j] + 1 > lengths[i]:
                lengths[i] = lengths[j] + 1
                parent[i] = j
    current = max(range(n), key=lambda i: lengths[i])
    result: list[int] = []
    while current != -1:
        result.append(seq[current])
        current = parent[current]
    result.reverse()
    return result


def _lower_bound(tails: list[int], value: int) -> tuple[int, int]:
    """Бинарный поиск позиции вставки значения в массив tails.

    Returns:
        (позиция вставки, число сравнений).
    """
    low = 0
    high = len(tails)
    comparisons = 0
    while low < high:
        middle = (low + high) // 2
        comparisons += 1
        if tails[middle] < value:
            low = middle + 1
        else:
            high = middle
    return low, comparisons


def lis_length_fast(seq: Sequence[int], stats: DPStats | None = None) -> int:
    """Длина НВП за O(n log n): алгоритм «паттерс» с массивом tails.

    tails[k] - минимальный возможный последний элемент возрастающей
    подпоследовательности длины k + 1 среди уже просмотренных элементов.
    """
    tails: list[int] = []
    comparisons = 0
    for value in seq:
        position, steps = _lower_bound(tails, value)
        comparisons += steps
        if position == len(tails):
            tails.append(value)
        else:
            tails[position] = value
    record_stats(stats, states=len(seq), comparisons=comparisons)
    return len(tails)


def lis_sequence_fast(seq: Sequence[int]) -> list[int]:
    """Восстановить одну НВП за O(n log n) с помощью массивов tails и parent."""
    tails: list[int] = []
    tail_index: list[int] = []
    parent = [-1] * len(seq)
    for index, value in enumerate(seq):
        position, _ = _lower_bound(tails, value)
        if position > 0:
            parent[index] = tail_index[position - 1]
        if position == len(tails):
            tails.append(value)
            tail_index.append(index)
        else:
            tails[position] = value
            tail_index[position] = index
    result: list[int] = []
    if tail_index:
        index = tail_index[-1]
        while index != -1:
            result.append(seq[index])
            index = parent[index]
    result.reverse()
    return result


# ---------------------------------------------------------------------------
# Задача 7. Минимальное число разрезов строки на палиндромы
# ---------------------------------------------------------------------------
def _pal_parts_table(text: str) -> tuple[list[int], int]:
    """Таблица P(i) - минимальное число палиндромных кусков для text[i:].

    Returns:
        (таблица значений, число выполненных проверок палиндромности).
    """
    n = len(text)
    dp = [0] * (n + 1)
    checks = 0
    for i in range(n - 1, -1, -1):
        best = INF
        for j in range(i, n):
            checks += 1
            if is_palindrome(text, i, j):
                candidate = 1 + dp[j + 1]
                if candidate < best:
                    best = candidate
        dp[i] = best
    return dp, checks


def min_palindrome_cuts_tab(text: str, stats: DPStats | None = None) -> int:
    """Минимальное число разрезов строки на палиндромы (итеративная динамика)."""
    if not text:
        return 0
    n = len(text)
    dp, checks = _pal_parts_table(text)
    record_stats(stats, states=n, comparisons=checks)
    return dp[0] - 1


def palindrome_partition_tab(text: str) -> list[str]:
    """Восстановить разбиение строки на минимальное число палиндромов."""
    if not text:
        return []
    n = len(text)
    dp, _ = _pal_parts_table(text)
    parts: list[str] = []
    i = 0
    while i < n:
        best_j = -1
        best_value = INF
        for j in range(i, n):
            if is_palindrome(text, i, j):
                candidate = 1 + dp[j + 1]
                if candidate < best_value:
                    best_value = candidate
                    best_j = j
        if best_j < 0:  # pragma: no cover - единственный символ всегда палиндром
            break
        parts.append(text[i : best_j + 1])
        i = best_j + 1
    return parts
