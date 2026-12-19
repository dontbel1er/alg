"""Хеш-функции для ключей реестра оборудования.

Содержит:
    simple_hash  - простейшая функция «ключ по модулю размера таблицы»;
    knuth_hash   - улучшенная функция на основе умножения на золотое сечение
                   (хеш Кнута);
    mix_hash     - финализатор Моррона (MurmurHash3 fmix32): xor-shift и
                   умножение, даёт хорошее перемешивание целочисленных ключей;
    djb2, sdbm   - строковые хеш-функции для отчёта.

Единая точка вызова - функция hash_key(key, table_size, func).
"""

from __future__ import annotations

from typing import Callable

#: Тип хеш-функции: (ключ, размер таблицы) -> адрес бакета.
HashFunc = Callable[[int, int], int]

#: Приближение к 2**32 / phi (золотое сечение), константа Кнута.
GOLDEN_RATIO: int = 2654435769

#: Константы финализатора Моррона (MurmurHash3 fmix32).
MURMUR_C1: int = 0x85EBCA6B
MURMUR_C2: int = 0xC2B2AE35

#: Маска 32-битного беззнакового числа.
MASK32: int = 0xFFFFFFFF


def simple_hash(key: int, table_size: int) -> int:
    """Простая хеш-функция: h(key) = key mod table_size.

    Достоинство - предельная простота и вычисление за O(1).
    Недостаток - ключи, отличающиеся на размер таблицы, попадают в один бакет.
    """
    return key % table_size


def knuth_hash(key: int, table_size: int) -> int:
    """Улучшенная функция Кнута: умножение на золотое сечение.

    Ключ умножается на константу, пропорциональную 2**32 / phi, поэтому
    старшие биты произведения «смешивают» исходные биты ключа. Из старших
    16 бит берётся адрес бакета.

    Шаги:
        mixed = (key * GOLDEN_RATIO) & MASK32   # перемешивание битов;
        return (mixed >> 16) % table_size        # старшие биты -> адрес.
    """
    mixed = (key * GOLDEN_RATIO) & MASK32
    return (mixed >> 16) % table_size


def mix_hash(key: int, table_size: int) -> int:
    """Финализатор Моррона (MurmurHash3 fmix32).

    Последовательность xor-shift и умножений даёт равномерное распределение
    адресов даже для «неудачных» последовательностей ключей (например, 1, 2, 3...).
    """
    h = key & MASK32
    h ^= h >> 16
    h = (h * MURMUR_C1) & MASK32
    h ^= h >> 13
    h = (h * MURMUR_C2) & MASK32
    h ^= h >> 16
    return h % table_size


def djb2(text: str) -> int:
    """Строковая хеш-функция djb2: h = h * 33 + код символа."""
    h = 5381
    for ch in text:
        h = (h * 33 + ord(ch)) & MASK32
    return h


def sdbm(text: str) -> int:
    """Строковая хеш-функция sdbm: h = c + (h << 6) + (h << 16) - h."""
    h = 0
    for ch in text:
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK32
    return h


#: Реестр доступных хеш-функций по имени.
HASH_FUNCTIONS: dict[str, HashFunc] = {
    "simple": simple_hash,
    "knuth": knuth_hash,
    "mix": mix_hash,
}

#: Имя хеш-функции, используемой по умолчанию.
DEFAULT_HASH: str = "mix"


def hash_key(key: int, table_size: int, func: HashFunc | str = DEFAULT_HASH) -> int:
    """Вычислить адрес бакета для целочисленного ключа.

    Аргументы:
        key: ключ (инвентарный номер).
        table_size: текущее число бакетов (позиций) таблицы.
        func: хеш-функция либо её имя из HASH_FUNCTIONS.

    Возвращает адрес в диапазоне [0, table_size).
    """
    if isinstance(func, str):
        try:
            func = HASH_FUNCTIONS[func]
        except KeyError:
            raise ValueError(f"неизвестная хеш-функция: {func!r}") from None
    if table_size <= 0:
        raise ValueError("размер таблицы должен быть положительным")
    return func(key, table_size) % table_size


def distribution_quality(keys: list[int], table_size: int, func: HashFunc | str) -> dict[str, int]:
    """Оценить равномерность распределения ключей по бакетам.

    Возвращает словарь: число непустых бакетов, максимальную длину цепочки,
    максимальное отклонение от идеального числа ключей в бакете и сумму
    квадратов отклонений (критерий хи-квадрат).
    """
    buckets: dict[int, int] = {}
    for key in keys:
        index = hash_key(key, table_size, func)
        buckets[index] = buckets.get(index, 0) + 1
    counts = list(buckets.values())
    expected = len(keys) / table_size if table_size else 0.0
    chi_square = sum((count - expected) ** 2 / expected for count in counts) if expected else 0.0
    return {
        "непустых бакетов": len(counts),
        "максимальная цепочка": max(counts) if counts else 0,
        "максимальное отклонение": int(max(abs(count - expected) for count in counts)) if counts else 0,
        "хи-квадрат": round(chi_square, 2),
    }
