"""Хеш-таблицы реестра оборудования.

Реализованы два способа разрешения совпадений хеш-адресов:

* закрытая адресация = элементы с одинаковым хеш-адресом находятся в одной
  внешней цепочке бакета - МЕТОД ЦЕПОЧЕК (ChainingHashTable);
* открытая адресация = все элементы хранятся прямо в массиве таблицы, а
  свободная позиция ищется пробированием: линейное, квадратичное пробирование
  и двойное хеширование (OpenAddressingHashTable).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from hash_functions import HashFunc, hash_key, mix_hash
from model import Equipment


class HashTable(ABC):
    """Общий интерфейс хеш-таблицы.

    Наследники обязаны реализовать insert, search, remove, items, size и
    table_size. Переопределяемый пересчёт (resize) остаётся в наследниках,
    поскольку стратегия роста у двух подходов различается.
    """

    @abstractmethod
    def insert(self, item: Equipment) -> bool:
        """Добавить или обновить запись.

        Возвращает True, если запись добавлена как новая, и False, если
        обновлена уже существующая запись с тем же идентификатором.
        """

    @abstractmethod
    def search(self, key: int) -> Equipment | None:
        """Найти запись по ключу либо None."""

    @abstractmethod
    def remove(self, key: int) -> bool:
        """Удалить запись по ключу. True - запись была найдена и удалена."""

    @abstractmethod
    def items(self) -> list[Equipment]:
        """Все записи таблицы в произвольном порядке."""

    @property
    @abstractmethod
    def size(self) -> int:
        """Число записей в таблице."""

    @property
    @abstractmethod
    def table_size(self) -> int:
        """Число бакетов (позиций) таблицы."""

    @property
    def load_factor(self) -> float:
        """Коэффициент заполнения: отношение числа записей к числу позиций."""
        return self.size / self.table_size

    def __len__(self) -> int:
        return self.size

    def __contains__(self, key: object) -> bool:
        return isinstance(key, int) and self.search(key) is not None


class ChainingHashTable(HashTable):
    """Хеш-таблица с закрытой адресацией: метод цепочек.

    Таблица состоит из массива бакетов. Каждый бакет хранит список записей -
    внешнюю цепочку. При совпадении хеш-адресов записи не вытесняют друг
    друга, а дописываются в конец цепочки бакета.

    Аргументы конструктора:
        table_size: начальное число бакетов.
        hash_func: хеш-функция (имя из hash_functions.HASH_FUNCTIONS или
            вызываемый объект).
        max_load_factor: порог коэффициента заполнения, при превышении которого
            таблица автоматически увеличивается.
    """

    def __init__(
        self,
        table_size: int = 13,
        hash_func: HashFunc | str = "mix",
        max_load_factor: float = 1.0,
    ) -> None:
        if table_size <= 0:
            raise ValueError("размер таблицы должен быть положительным")
        if max_load_factor <= 0:
            raise ValueError("порог заполнения должен быть положительным")
        self._buckets: list[list[Equipment]] = [[] for _ in range(table_size)]
        self._hash_func: HashFunc | str = hash_func
        self._max_load_factor: float = max_load_factor
        self._size: int = 0
        self._collisions: int = 0
        self._comparisons: int = 0

    # --- основные операции -------------------------------------------------

    def insert(self, item: Equipment) -> bool:
        """Добавить запись в конец цепочки её бакета."""
        if self._size + 1 > self._max_load_factor * self.table_size:
            self.resize(self.table_size * 2)
        index = hash_key(item.id, self.table_size, self._hash_func)
        bucket = self._buckets[index]
        for position, existing in enumerate(bucket):
            self._comparisons += 1
            if existing.id == item.id:
                bucket[position] = item  # обновление существующей записи
                return False
        bucket.append(item)
        self._size += 1
        if len(bucket) > 1:
            self._collisions += 1  # состоялась коллизия хеш-адресов
        return True

    def search(self, key: int) -> Equipment | None:
        """Найти запись, просмотрев цепочку бакета."""
        index = hash_key(key, self.table_size, self._hash_func)
        for existing in self._buckets[index]:
            self._comparisons += 1
            if existing.id == key:
                return existing
        return None

    def remove(self, key: int) -> bool:
        """Удалить запись из цепочки бакета."""
        index = hash_key(key, self.table_size, self._hash_func)
        bucket = self._buckets[index]
        for position, existing in enumerate(bucket):
            self._comparisons += 1
            if existing.id == key:
                del bucket[position]
                self._size -= 1
                return True
        return False

    def items(self) -> list[Equipment]:
        """Все записи таблицы (обход бакетов по порядку)."""
        result: list[Equipment] = []
        for bucket in self._buckets:
            result.extend(bucket)
        return result

    # --- служебные операции -------------------------------------------------

    @property
    def size(self) -> int:
        return self._size

    @property
    def table_size(self) -> int:
        return len(self._buckets)

    @property
    def max_load_factor(self) -> float:
        return self._max_load_factor

    @property
    def collisions(self) -> int:
        """Число коллизий: сколько раз запись попала в непустой бакет."""
        return self._collisions

    @property
    def comparisons(self) -> int:
        """Число сравнений ключей, выполненных при поиске и вставке."""
        return self._comparisons

    def resize(self, new_size: int) -> None:
        """Пересоздать таблицу с новым числом бакетов (рехеширование).

        Все записи пересчитывают свой хеш-адрес и переносятся в новые
        бакеты, поэтому структура цепочек меняется.
        """
        if new_size <= 0:
            raise ValueError("размер таблицы должен быть положительным")
        old_items = self.items()
        self._buckets = [[] for _ in range(new_size)]
        self._size = 0
        for item in old_items:
            index = hash_key(item.id, new_size, self._hash_func)
            self._buckets[index].append(item)
            self._size += 1

    def buckets_view(self) -> list[list[Equipment]]:
        """Содержимое бакетов - используется для наглядной демонстрации."""
        return [list(bucket) for bucket in self._buckets]

    def statistics(self) -> dict[str, float | int]:
        """Сводные характеристики таблицы."""
        lengths = [len(bucket) for bucket in self._buckets]
        occupied = [length for length in lengths if length > 0]
        return {
            "бакетов": self.table_size,
            "записей": self._size,
            "коэффициент заполнения": round(self.load_factor, 3),
            "средняя длина цепочки": round(self._size / self.table_size, 3),
            "максимальная длина цепочки": max(lengths) if lengths else 0,
            "минимальная длина цепочки": min(lengths) if lengths else 0,
            "непустых бакетов": len(occupied),
            "пустых бакетов": self.table_size - len(occupied),
            "коллизий": self._collisions,
            "сравнений ключей": self._comparisons,
        }


class _Tombstone:
    """Метка удаления (tombstone) в открытой адресации.

    Удалённый элемент нельзя просто заменить пустой ячейкой: цепочка
    пробирования оборвётся, и ключи, стоявшие дальше по последовательности
    пробирования, станут ненайденными. Вместо пустой ячейки ставится метка.
    """

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - служебное представление
        return "<TOMBSTONE>"


#: Специальный объект-метка удаления.
TOMBSTONE = _Tombstone()


class _TableFull(Exception):
    """Внутреннее исключение: пробирование не нашло свободной позиции."""


class OpenAddressingHashTable(HashTable):
    """Хеш-таблица с открытой адресацией.

    Все записи хранятся прямо в массиве таблицы. При совпадении хеш-адресов
    поиск свободной позиции выполняется пробированием:

        linear     - (h + i) mod m;
        quadratic  - (h + i*i) mod m;
        double     - (h1 + i*h2) mod m.

    Удаление выполняется через tombstone (метку удаления).

    Аргументы конструктора:
        table_size: начальное число позиций таблицы.
        probe: стратегия пробирования ("linear", "quadratic", "double").
        hash_func: хеш-функция для основного адреса.
        max_load_factor: порог коэффициента заполнения для автоматического
            увеличения таблицы.
    """

    PROBE_STRATEGIES: tuple[str, str, str] = ("linear", "quadratic", "double")

    def __init__(
        self,
        table_size: int = 13,
        probe: str = "linear",
        hash_func: HashFunc | str = "mix",
        max_load_factor: float = 0.75,
    ) -> None:
        if table_size <= 0:
            raise ValueError("размер таблицы должен быть положительным")
        if probe not in self.PROBE_STRATEGIES:
            raise ValueError(
                f"неизвестная стратегия пробирования: {probe!r}; "
                f"допустимо: {', '.join(self.PROBE_STRATEGIES)}"
            )
        if max_load_factor <= 0:
            raise ValueError("порог заполнения должен быть положительным")
        self._slots: list[Equipment | _Tombstone | None] = [None] * table_size
        self._probe: str = probe
        self._hash_func: HashFunc | str = hash_func
        self._max_load_factor: float = max_load_factor
        self._size: int = 0
        self._tombstones: int = 0
        self._probes: int = 0
        self._operations: int = 0

    # --- вычисление адреса пробирования ------------------------------------

    def _second_hash(self, key: int) -> int:
        """Шаг двойного хеширования: h2(key) - гарантированно не нулевой.

        Шаг делается нечётным, если размер таблицы - степень двойки, чтобы
        он взаимно прост с размером таблицы и обход посещал все позиции.
        """
        step = mix_hash(key, self.table_size - 1) % (self.table_size - 1) + 1
        if self.table_size & (self.table_size - 1) == 0:
            step |= 1
        return step

    def _probe_index(self, key: int, step: int) -> int:
        """Адрес позиции при шаге пробирования step (нумерация с нуля)."""
        base = hash_key(key, self.table_size, self._hash_func)
        if self._probe == "linear":
            return (base + step) % self.table_size
        if self._probe == "quadratic":
            return (base + step * step) % self.table_size
        return (base + step * self._second_hash(key)) % self.table_size

    # --- основные операции -------------------------------------------------

    def insert(self, item: Equipment) -> bool:
        """Вставить запись, при необходимости увеличив таблицу."""
        if self._size + 1 > self._max_load_factor * self.table_size:
            self.resize(self._grow_size())
        elif self._size + self._tombstones >= self.table_size:
            # таблица забита метками удаления - полезно «подчистить» её
            self.resize(self.table_size)
        try:
            return self._insert(item)
        except _TableFull:
            # выбранная последовательность пробирования не нашла места
            self.resize(self._grow_size())
            return self._insert(item)

    def _insert(self, item: Equipment) -> bool:
        """Вставка без контроля заполнения (используется и при resize)."""
        first_free: int | None = None  # позиция первой встреченной метки удаления
        for step in range(self.table_size):
            index = self._probe_index(item.id, step)
            self._probes += 1
            slot = self._slots[index]
            if slot is None:
                target = first_free if first_free is not None else index
                self._slots[target] = item
                self._size += 1
                if first_free is not None:
                    self._tombstones -= 1
                return True
            if isinstance(slot, Equipment):
                if slot.id == item.id:
                    self._slots[index] = item  # обновление существующей записи
                    return False
            elif first_free is None:
                first_free = index
        if first_free is not None:
            self._slots[first_free] = item
            self._size += 1
            self._tombstones -= 1
            return True
        raise _TableFull()

    def search(self, key: int) -> Equipment | None:
        """Найти запись по ключу.

        Обход продолжается сквозь метки удаления и прерывается на первой
        пустой ячейке: до неё ключ отсутствует.
        """
        self._operations += 1
        for step in range(self.table_size):
            index = self._probe_index(key, step)
            self._probes += 1
            slot = self._slots[index]
            if slot is None:
                return None
            if isinstance(slot, Equipment) and slot.id == key:
                return slot
        return None

    def remove(self, key: int) -> bool:
        """Удалить запись, заменив её меткой удаления (tombstone)."""
        self._operations += 1
        for step in range(self.table_size):
            index = self._probe_index(key, step)
            self._probes += 1
            slot = self._slots[index]
            if slot is None:
                return False
            if isinstance(slot, Equipment) and slot.id == key:
                self._slots[index] = TOMBSTONE
                self._size -= 1
                self._tombstones += 1
                return True
        return False

    def items(self) -> list[Equipment]:
        """Все неудалённые записи таблицы."""
        return [slot for slot in self._slots if isinstance(slot, Equipment)]

    # --- служебные операции -------------------------------------------------

    @property
    def size(self) -> int:
        return self._size

    @property
    def table_size(self) -> int:
        return len(self._slots)

    @property
    def tombstones(self) -> int:
        return self._tombstones

    @property
    def probe(self) -> str:
        return self._probe

    @property
    def max_load_factor(self) -> float:
        return self._max_load_factor

    @property
    def probes(self) -> int:
        """Суммарное число проб (проверенных позиций) за всё время работы."""
        return self._probes

    def _grow_size(self) -> int:
        """Новый размер таблицы при автоматическом увеличении.

        Для квадратичного пробирования берётся ближайшее простое число:
        на степени двойки последовательность h + i*i обходит лишь часть
        позиций, а на простом модуле она разнообразнее.
        """
        if self._probe == "quadratic":
            return _next_prime(self.table_size * 2)
        return self.table_size * 2

    def resize(self, new_size: int) -> None:
        """Пересоздать таблицу (рехеширование), убрав метки удаления."""
        if new_size <= 0:
            raise ValueError("размер таблицы должен быть положительным")
        old_items = self.items()
        self._slots = [None] * new_size
        self._size = 0
        self._tombstones = 0
        for item in old_items:
            self._insert(item)

    def slots_view(self) -> list[str]:
        """Текстовое представление массива таблицы - для демонстрации.

        "." - свободная позиция, "x" - метка удаления (tombstone),
        иначе - инвентарный номер записи.
        """
        view: list[str] = []
        for slot in self._slots:
            if slot is None:
                view.append(".")
            elif isinstance(slot, _Tombstone):
                view.append("x")
            else:
                view.append(str(slot.id))
        return view

    def statistics(self) -> dict[str, float | int]:
        """Сводные характеристики таблицы."""
        occupied = sum(1 for slot in self._slots if slot is not None)
        longest = _longest_run(self._slots)
        return {
            "позиций": self.table_size,
            "записей": self._size,
            "меток удаления": self._tombstones,
            "коэффициент заполнения": round(self.load_factor, 3),
            "занятых позиций": occupied,
            "пустых позиций": self.table_size - occupied,
            "максимальный кластер": longest,
            "всего проб": self._probes,
            "операций поиска/удаления": self._operations,
            "проб на операцию": round(self._probes / self._operations, 2) if self._operations else 0.0,
        }


def _is_prime(number: int) -> bool:
    """Проверка простоты числа перебором делителей до квадратного корня."""
    if number < 2:
        return False
    if number % 2 == 0:
        return number == 2
    divisor = 3
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 2
    return True


def _next_prime(number: int) -> int:
    """Ближайшее простое число, не меньшее number."""
    candidate = max(3, number)
    if candidate % 2 == 0:
        candidate += 1
    while not _is_prime(candidate):
        candidate += 2
    return candidate


def _longest_run(slots: list[Equipment | _Tombstone | None]) -> int:
    """Длина самого длинного непрерывного кластера занятых позиций.

    Кластер - подряд идущие позиции с записями или метками удаления.
    Именно кластеры заставляют линейное пробирование «пробегать» длинные
    участки таблицы.
    """
    longest = 0
    current = 0
    for slot in slots:
        if slot is None:
            current = 0
        else:
            current += 1
            longest = max(longest, current)
    return longest
