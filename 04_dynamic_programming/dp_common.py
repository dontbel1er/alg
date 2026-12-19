"""Общие вспомогательные элементы для задач динамического программирования.

Модуль содержит то, что одинаково нужно и рекурсивной (сверху вниз), и
итеративной (снизу вверх) реализациям:

    * DPStats       - счётчики вычислений для сравнения двух подходов;
    * record_stats()- запись накопленных счётчиков в объект статистики;
    * IdentityKey   - ключ кэша мемоизации с быстрым хешем;
    * is_palindrome() - проверка палиндромности подстроки;
    * INF           - условная бесконечность для задач минимизации.
"""

from __future__ import annotations

from typing import Any

INF = 10 ** 18
"""Условная бесконечность: заведомо больше любой разумной стоимости."""


class DPStats:
    """Счётчики вычислений при решении задачи динамикой.

    Атрибуты:
        calls:       число вызовов рекурсивной функции (вместе с попаданиями в кэш);
        hits:        число вызовов, обслуженных из кэша (без нового вычисления);
        misses:      число вычислений подзадач «с нуля» (по сути размер кэша);
        comparisons: число сравнений, выполненных в переходах.
    """

    __slots__ = ("calls", "hits", "misses", "comparisons")

    def __init__(self) -> None:
        self.calls = 0
        self.hits = 0
        self.misses = 0
        self.comparisons = 0

    def reset(self) -> None:
        """Обнулить все счётчики (нужно перед каждым измерением времени)."""
        self.calls = 0
        self.hits = 0
        self.misses = 0
        self.comparisons = 0

    @property
    def computed(self) -> int:
        """Число вычисленных подзадач (синоним misses)."""
        return self.misses

    def __repr__(self) -> str:
        return (
            f"DPStats(calls={self.calls}, hits={self.hits}, "
            f"misses={self.misses}, comparisons={self.comparisons})"
        )


def record_stats(stats: DPStats | None, states: int = 0, comparisons: int = 0) -> None:
    """Записать счётчики в объект статистики (если он передан).

    Args:
        stats:       объект счётчиков; None - запись пропускается;
        states:      число вычисленных состояний (ячеек таблицы);
        comparisons: число сравнений в переходах.
    """
    if stats is None:
        return
    stats.misses += states
    stats.comparisons += comparisons


class IdentityKey:
    """Ключ кэша мемоизации для состояний вида «последовательность + индекс».

    Хеш вычисляется один раз при создании ключа, а сравнение выполняется по
    идентичности последовательности. Поэтому обращение к кэшу не требует
    повторного хеширования всей последовательности (для кортежа из n чисел
    это стоило бы O(n) на каждый вызов).

    Атрибуты:
        sequence: последовательность, к которой относится состояние;
        index:    номер состояния внутри последовательности.
    """

    __slots__ = ("sequence", "index", "_hash")

    def __init__(self, sequence: Any, index: int) -> None:
        self.sequence = sequence
        self.index = index
        self._hash = hash((id(sequence), index))

    def __hash__(self) -> int:
        return self._hash

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, IdentityKey):
            return NotImplemented
        return self.index == other.index and self.sequence is other.sequence

    def __repr__(self) -> str:
        return f"IdentityKey(index={self.index})"


def is_palindrome(text: str, left: int, right: int) -> bool:
    """Проверить, является ли срез text[left..right] палиндромом.

    Сравнение идёт от краёв к центру, поэтому проверка занимает
    O(right - left + 1) операций.
    """
    while left < right:
        if text[left] != text[right]:
            return False
        left += 1
        right -= 1
    return True
