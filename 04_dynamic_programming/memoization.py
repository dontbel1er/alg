"""Рекурсия с мемоизацией - подход «сверху вниз» (top-down).

Каждая задача решена рекурсивной функцией, результаты подзадач запоминаются
в кэше декоратора @memo. Подход повторяет структуру математической
рекуррентной формулы почти буквально, поэтому удобен как «черновик» решения:
формула пишется сразу, а кэш не даёт считать одну и ту же подзадачу дважды.

Состав модуля:
    * задача 1 - числа Фибоначчи: линейное вычисление и быстрое удвоение;
    * задача 2 - наибольшая общая подпоследовательность (НОП);
    * задача 3 - редакционное расстояние (Левенштейн);
    * задача 4 - рюкзак 0/1 с восстановлением выбранных предметов;
    * задача 5 - размен суммы: минимум стоимости и минимум числа монет;
    * задача 6 - наибольшая возрастающая подпоследовательность (НВП);
    * задача 7 - минимальное число разрезов строки на палиндромы.
"""

from __future__ import annotations

import functools
from typing import Any, Callable, Sequence

from dp_common import INF, DPStats, IdentityKey, is_palindrome

__all__ = [
    "memo",
    "clear_caches",
    "fib_memo",
    "fib_fast_memo",
    "lcs_length_memo",
    "lcs_sequence_memo",
    "edit_distance_memo",
    "knapsack_memo",
    "min_cost_change_memo",
    "min_coins_count_memo",
    "coin_change_plan_memo",
    "lis_length_memo",
    "lis_sequence_memo",
    "min_palindrome_cuts_memo",
    "palindrome_partition_memo",
]

# Все обёртки, созданные декоратором @memo: по ним удобно сбрасывать кэши.
_MEMOIZED: list[Callable[..., Any]] = []


def memo(
    func: Callable[..., Any] | None = None,
    *,
    key: Callable[..., Any] | None = None,
) -> Callable[..., Any]:
    """Декоратор мемоизации: запоминает результат функции по набору аргументов.

    Аргументы:
        func: функция, которую нужно закешировать (для использования как
            @memo без скобок);
        key: необязательная функция построения ключа кэша. По умолчанию ключом
            служит кортеж позиционных аргументов. Свой key нужен, когда в
            состояние входит длинная последовательность: её хеширование при
            каждом обращении к кэшу линейно по длине.

    Возвращает обёртку с дополнительными атрибутами:
        cache       - словарь кэша;
        stats       - счётчики DPStats (calls, hits, misses, comparisons);
        reset()     - очистить кэш и обнулить счётчики;
        cache_clear()- очистить только кэш.

    Пример:
        @memo
        def fib(n: int) -> int:
            return n if n < 2 else fib(n - 1) + fib(n - 2)
    """

    def decorate(target: Callable[..., Any]) -> Callable[..., Any]:
        cache: dict[Any, Any] = {}
        stats = DPStats()

        @functools.wraps(target)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            cache_key = key(*args, **kwargs) if key is not None else args
            stats.calls += 1
            if cache_key in cache:
                stats.hits += 1
                return cache[cache_key]
            stats.misses += 1
            result = target(*args, **kwargs)
            cache[cache_key] = result
            return result

        def reset() -> None:
            """Очистить кэш и обнулить счётчики."""
            cache.clear()
            stats.reset()

        wrapper.cache = cache  # type: ignore[attr-defined]
        wrapper.stats = stats  # type: ignore[attr-defined]
        wrapper.reset = reset  # type: ignore[attr-defined]
        wrapper.cache_clear = cache.clear  # type: ignore[attr-defined]
        _MEMOIZED.append(wrapper)
        return wrapper

    if func is None:
        return decorate
    return decorate(func)


def clear_caches() -> None:
    """Очистить кэши и счётчики всех мемоизированных функций модуля."""
    for wrapper in _MEMOIZED:
        wrapper.reset()


def _proxy(inner: Callable[..., Any], outer: Callable[..., Any]) -> None:
    """Пробросить кэш и счётчики внутренней функции на публичную обёртку."""
    outer.stats = inner.stats  # type: ignore[attr-defined]
    outer.reset = inner.reset  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Задача 1. Числа Фибоначчи
# ---------------------------------------------------------------------------
@memo
def _fib(n: int) -> int:
    """Число Фибоначчи рекурсией сверху вниз.

    Рекуррентная формула: F(0) = 0, F(1) = 1, F(n) = F(n-1) + F(n-2).

    Без мемоизации дерево вызовов имеет O(2^n) листьев, с мемоизацией
    вычисляются только n + 1 различных подзадач.
    """
    if n <= 1:
        return n
    return _fib(n - 1) + _fib(n - 2)


def fib_memo(n: int) -> int:
    """Публичная обёртка: F(n) рекурсией сверху вниз с мемоизацией."""
    if n < 0:
        raise ValueError("Индекс Фибоначчи не может быть отрицательным")
    return _fib(n)


_proxy(_fib, fib_memo)


@memo
def _fib_pair(n: int) -> tuple[int, int]:
    """Пара (F(n), F(n+1)), вычисляемая методом быстрого удвоения.

    Идентичности быстрого удвоения:
        F(2k)   = F(k) * (2 * F(k+1) - F(k)),
        F(2k+1) = F(k)^2 + F(k+1)^2.

    Каждый рекурсивный вызов уменьшает аргумент вдвое, поэтому различных
    подзадач всего O(log n).
    """
    if n == 0:
        return (0, 1)
    a, b = _fib_pair(n // 2)
    c = a * (2 * b - a)  # F(2k)
    d = a * a + b * b  # F(2k+1)
    if n % 2 == 0:
        return (c, d)
    return (d, c + d)


def fib_fast_memo(n: int) -> int:
    """F(n) быстрым удвоением: рекурсия с делением пополам, O(log n) подзадач."""
    if n < 0:
        raise ValueError("Индекс Фибоначчи не может быть отрицательным")
    return _fib_pair(n)[0]


_proxy(_fib_pair, fib_fast_memo)


# ---------------------------------------------------------------------------
# Задача 2. Наибольшая общая подпоследовательность
# ---------------------------------------------------------------------------
@memo
def _lcs_length(a: str, b: str, i: int, j: int) -> int:
    """L(i, j) - длина НОП суффиксов a[i:] и b[j:].

    Формула:
        L(i, j) = 1 + L(i-1, j-1),          если a[i-1] == b[j-1];
        L(i, j) = max(L(i-1, j), L(i, j-1)), иначе;
        L(0, j) = L(i, 0) = 0.
    """
    if i == 0 or j == 0:
        return 0
    if a[i - 1] == b[j - 1]:
        _lcs_length.stats.comparisons += 1
        return 1 + _lcs_length(a, b, i - 1, j - 1)
    _lcs_length.stats.comparisons += 1
    up = _lcs_length(a, b, i - 1, j)
    left = _lcs_length(a, b, i, j - 1)
    return up if up >= left else left


def lcs_length_memo(a: str, b: str) -> int:
    """Длина наибольшей общей подпоследовательности (рекурсия с мемоизацией)."""
    return _lcs_length(a, b, len(a), len(b))


_proxy(_lcs_length, lcs_length_memo)


def lcs_sequence_memo(a: str, b: str) -> str:
    """Восстановить одну НОП рекурсивным обходом дерева решений.

    Возвращает подпоследовательность, являющуюся общей для a и b.
    """
    if not a or not b:
        return ""

    def build(i: int, j: int, buffer: list[str]) -> None:
        if i == 0 or j == 0:
            return
        if a[i - 1] == b[j - 1]:
            buffer.append(a[i - 1])
            build(i - 1, j - 1, buffer)
            return
        if _lcs_length(a, b, i - 1, j) >= _lcs_length(a, b, i, j - 1):
            build(i - 1, j, buffer)
        else:
            build(i, j - 1, buffer)

    buffer: list[str] = []
    build(len(a), len(b), buffer)
    buffer.reverse()
    return "".join(buffer)


# ---------------------------------------------------------------------------
# Задача 3. Редакционное расстояние (Левенштейн)
# ---------------------------------------------------------------------------
@memo
def _edit_distance(a: str, b: str, i: int, j: int) -> int:
    """D(i, j) - минимальное число правок для превращения a[:i] в b[:j].

    Формула:
        D(i, j) = D(i-1, j-1),                              если a[i-1] == b[j-1];
        D(i, j) = 1 + min(D(i-1, j), D(i, j-1), D(i-1, j-1)), иначе;
        D(i, 0) = i (удаления), D(0, j) = j (вставки).
    """
    if i == 0:
        return j
    if j == 0:
        return i
    if a[i - 1] == b[j - 1]:
        _edit_distance.stats.comparisons += 1
        return _edit_distance(a, b, i - 1, j - 1)
    _edit_distance.stats.comparisons += 1
    delete = _edit_distance(a, b, i - 1, j)  # удаление символа a[i-1]
    insert = _edit_distance(a, b, i, j - 1)  # вставка символа b[j-1]
    replace = _edit_distance(a, b, i - 1, j - 1)  # замена символа
    return 1 + min(delete, insert, replace)


def edit_distance_memo(a: str, b: str) -> int:
    """Редакционное расстояние Левенштейна (рекурсия с мемоизацией)."""
    return _edit_distance(a, b, len(a), len(b))


_proxy(_edit_distance, edit_distance_memo)


# ---------------------------------------------------------------------------
# Задача 4. Рюкзак 0/1
# ---------------------------------------------------------------------------
@memo
def _knapsack_value(
    weights: tuple[int, ...],
    values: tuple[int, ...],
    i: int,
    capacity: int,
) -> int:
    """K(i, c) - максимальная стоимость первых i предметов при вместимости c.

    Формула:
        K(i, c) = K(i-1, c),                                если w[i-1] > c;
        K(i, c) = max(K(i-1, c), K(i-1, c-w[i-1]) + v[i-1]), иначе;
        K(0, c) = 0, K(i, 0) = 0.
    """
    if i == 0 or capacity <= 0:
        return 0
    if weights[i - 1] > capacity:
        _knapsack_value.stats.comparisons += 1
        return _knapsack_value(weights, values, i - 1, capacity)
    _knapsack_value.stats.comparisons += 1
    take = values[i - 1] + _knapsack_value(weights, values, i - 1, capacity - weights[i - 1])
    skip = _knapsack_value(weights, values, i - 1, capacity)
    return take if take >= skip else skip


def knapsack_memo(
    weights: Sequence[int],
    values: Sequence[int],
    capacity: int,
) -> tuple[int, list[int]]:
    """Рюкзак 0/1 рекурсией с мемоизацией.

    Returns:
        (максимальная стоимость, список индексов выбранных предметов).
    """
    if len(weights) != len(values):
        raise ValueError("Списки весов и стоимостей должны иметь одинаковую длину")
    if capacity < 0:
        raise ValueError("Вместимость рюкзака не может быть отрицательной")
    w = tuple(weights)
    v = tuple(values)
    n = len(w)

    best = _knapsack_value(w, v, n, capacity)

    # Восстановление: идём от полного набора к пустому, сверяясь с кэшем.
    chosen: list[int] = []
    i = n
    rest = capacity
    while i > 0:
        if _knapsack_value(w, v, i, rest) == _knapsack_value(w, v, i - 1, rest):
            i -= 1
            continue
        chosen.append(i - 1)
        rest -= w[i - 1]
        i -= 1
    chosen.reverse()
    return best, chosen


_proxy(_knapsack_value, knapsack_memo)


# ---------------------------------------------------------------------------
# Задача 5. Размен суммы (неограниченное число монет)
# ---------------------------------------------------------------------------
@memo
def _min_cost(coins: tuple[tuple[int, int], ...], amount: int) -> int:
    """C(a) - минимальная стоимость набора монет на сумму a.

    Формула:
        C(0) = 0,
        C(a) = min(cost(c) + C(a - c)) по всем номиналам c <= a;
        если подходящего разложения нет - INF.

    Монет каждого номинала можно взять сколько угодно, поэтому переход
    ведёт к меньшей сумме (a - c < a) и допускает повторное использование.
    """
    if amount == 0:
        return 0
    if amount < 0:
        return INF
    best = INF
    for denomination, cost in coins:
        if denomination <= amount:
            _min_cost.stats.comparisons += 1
            tail = _min_cost(coins, amount - denomination)
            if tail < INF and tail + cost < best:
                best = tail + cost
    return best


def min_cost_change_memo(
    coins: Sequence[tuple[int, int]],
    amount: int,
) -> int:
    """Минимальная стоимость размена суммы (рекурсия с мемоизацией).

    Args:
        coins: пары (номинал, стоимость одной монеты);
        amount: сумма, которую нужно набрать.
    """
    if amount < 0:
        raise ValueError("Сумма не может быть отрицательной")
    return _min_cost(tuple((int(d), int(c)) for d, c in coins), amount)


_proxy(_min_cost, min_cost_change_memo)


@memo
def _min_count(denominations: tuple[int, ...], amount: int) -> int:
    """N(a) - минимальное число монет на сумму a.

    Формула:
        N(0) = 0,
        N(a) = 1 + min(N(a - d)) по всем номиналам d <= a;
        если разложения нет - INF.
    """
    if amount == 0:
        return 0
    if amount < 0:
        return INF
    best = INF
    for denomination in denominations:
        if denomination <= amount:
            _min_count.stats.comparisons += 1
            tail = _min_count(denominations, amount - denomination)
            if tail < INF and tail + 1 < best:
                best = tail + 1
    return best


def min_coins_count_memo(denominations: Sequence[int], amount: int) -> int:
    """Минимальное число монет для набора суммы (рекурсия с мемоизацией)."""
    if amount < 0:
        raise ValueError("Сумма не может быть отрицательной")
    return _min_count(tuple(int(d) for d in denominations), amount)


_proxy(_min_count, min_coins_count_memo)


def coin_change_plan_memo(denominations: Sequence[int], amount: int) -> list[int]:
    """Восстановить набор монет минимального количества (рекурсия по кэшу)."""
    if amount <= 0:
        return []
    denoms = tuple(int(d) for d in denominations)
    plan: list[int] = []
    rest = amount
    while rest > 0:
        current = _min_count(denoms, rest)
        if current >= INF:
            return []
        for denomination in denoms:
            if denomination <= rest and _min_count(denoms, rest - denomination) + 1 == current:
                plan.append(denomination)
                rest -= denomination
                break
        else:  # pragma: no cover - защита от зацикливания
            return []
    return plan


# ---------------------------------------------------------------------------
# Задача 6. Наибольшая возрастающая подпоследовательность
# ---------------------------------------------------------------------------
@memo(key=lambda values, i: IdentityKey(values, i))
def _lis_length(values: tuple[int, ...], i: int) -> int:
    """L(i) - длина наибольшей возрастающей подпоследовательности,

    заканчивающейся элементом values[i].

    Формула:
        L(i) = 1 + max(L(j)) по всем j < i, для которых values[j] < values[i];
        при отсутствии таких j - L(i) = 1.
    """
    best = 1
    for j in range(i):
        _lis_length.stats.comparisons += 1
        if values[j] < values[i]:
            candidate = _lis_length(values, j) + 1
            if candidate > best:
                best = candidate
    return best


def lis_length_memo(seq: Sequence[int]) -> int:
    """Длина НВП (рекурсия с мемоизацией, O(n^2))."""
    values = tuple(seq)
    _lis_length.reset()  # последовательность сменилась - старые записи не нужны
    n = len(values)
    if n == 0:
        return 0
    best = 0
    for i in range(n):
        candidate = _lis_length(values, i)
        if candidate > best:
            best = candidate
    return best


_proxy(_lis_length, lis_length_memo)


def lis_sequence_memo(seq: Sequence[int]) -> list[int]:
    """Восстановить одну НВП по значениям длин, вычисленным рекурсией."""
    values = tuple(seq)
    n = len(values)
    if n == 0:
        return []
    lengths = [_lis_length(values, i) for i in range(n)]
    current = max(range(n), key=lambda i: lengths[i])
    result: list[int] = []
    while True:
        result.append(values[current])
        predecessor = -1
        for j in range(current):
            if values[j] < values[current] and lengths[j] == lengths[current] - 1:
                predecessor = j
        if predecessor < 0:
            break
        current = predecessor
    result.reverse()
    return result


# ---------------------------------------------------------------------------
# Задача 7. Минимальное число разрезов строки на палиндромы
# ---------------------------------------------------------------------------
@memo
def _pal_parts(text: str, i: int) -> int:
    """P(i) - минимальное число палиндромных кусков для суффикса text[i:].

    Формула:
        P(len(text)) = 0,
        P(i) = 1 + min(P(j+1)) по всем j >= i, для которых text[i..j] -
        палиндром.
    """
    if i >= len(text):
        return 0
    best = INF
    for j in range(i, len(text)):
        _pal_parts.stats.comparisons += 1
        if is_palindrome(text, i, j):
            candidate = 1 + _pal_parts(text, j + 1)
            if candidate < best:
                best = candidate
    return best


def min_palindrome_cuts_memo(text: str) -> int:
    """Минимальное число разрезов строки на палиндромы (рекурсия с мемоизацией)."""
    if not text:
        return 0
    return _pal_parts(text, 0) - 1


_proxy(_pal_parts, min_palindrome_cuts_memo)


def palindrome_partition_memo(text: str) -> list[str]:
    """Восстановить разбиение строки на минимальное число палиндромов."""
    if not text:
        return []
    parts: list[str] = []
    i = 0
    while i < len(text):
        best_j = -1
        best_value = INF
        for j in range(i, len(text)):
            if is_palindrome(text, i, j):
                candidate = 1 + _pal_parts(text, j + 1)
                if candidate < best_value:
                    best_value = candidate
                    best_j = j
        if best_j < 0:  # pragma: no cover - единственный символ всегда палиндром
            break
        parts.append(text[i : best_j + 1])
        i = best_j + 1
    return parts
