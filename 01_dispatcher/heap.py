"""Двоичная куча и сортировка кучей.

Куча хранится в массиве (список Python) в «плотном» представлении:
    корень            - индекс 0;
    левый ребёнок i   - 2*i + 1;
    правый ребёнок i  - 2*i + 2;
    родитель i        - (i - 1) // 2.

Реализованы:
    * построение максимальной кучи снизу вверх (Floyd, O(n));
    * восстановление свойства кучи: «вверх» (sift_up) и «вниз» (sift_down);
    * операции: вставка, извлечение максимума, просмотр вершины;
    * сортировка кучей (heap sort) - сортировка по неубыванию.
"""

from __future__ import annotations

from typing import Callable, Iterable, List, Sequence, TypeVar

T = TypeVar("T")


class BinaryMaxHeap:
    """Максимальная двоичная куча на основе массива.

    Инвариант: для любого узла i ключ элемента не меньше ключей его детей,
    поэтому максимум всегда находится в корне (индекс 0).
    """

    __slots__ = ("_items", "_key")

    def __init__(self, key: Callable[[T], object] | None = None, items: Iterable[T] | None = None):
        """Создать кучу.

        Args:
            key: функция извлечения ключа сравнения; по умолчанию сам элемент.
            items: начальный набор элементов (куча будет перестроена).
        """
        self._key: Callable[[T], object] = key if key is not None else (lambda x: x)
        self._items: List[T] = list(items) if items is not None else []
        if items is not None:
            self.build_heap()

    # ------------------------------------------------------------------ размер
    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)

    @property
    def size(self) -> int:
        """Количество элементов в куче."""
        return len(self._items)

    def to_array(self) -> List[T]:
        """Вернуть внутренний массив кучи (копию) - представление кучи массивом."""
        return list(self._items)

    def __repr__(self) -> str:
        return f"BinaryMaxHeap({self._items!r})"

    # ------------------------------------------------------------- структура
    def _parent(self, i: int) -> int:
        return (i - 1) // 2

    def _left(self, i: int) -> int:
        return 2 * i + 1

    def _right(self, i: int) -> int:
        return 2 * i + 2

    # ------------------------------------------------- восстановление свойства
    def sift_up(self, index: int) -> None:
        """Поднять элемент с позиции index вверх до восстановления свойства кучи.

        Вызывается после вставки элемента в конец массива.
        """
        items = self._items
        while index > 0:
            parent = self._parent(index)
            if self._key(items[index]) > self._key(items[parent]):
                items[index], items[parent] = items[parent], items[index]
                index = parent
            else:
                break

    def sift_down(self, index: int) -> None:
        """Опустить элемент с позиции index вниз до восстановления свойства кучи.

        Вызывается после удаления корня: на место максимума переносится последний
        элемент, который нужно «вдавить» вниз по дереву.
        """
        items = self._items
        size = len(items)
        while True:
            left, right = self._left(index), self._right(index)
            largest = index
            if left < size and self._key(items[left]) > self._key(items[largest]):
                largest = left
            if right < size and self._key(items[right]) > self._key(items[largest]):
                largest = right
            if largest == index:
                break
            items[index], items[largest] = items[largest], items[index]
            index = largest

    # ------------------------------------------------------------- построение
    def build_heap(self) -> None:
        """Построить максимальную кучу из текущего массива снизу вверх.

        Сложность: O(n) - вызывается sift_down для всех внутренних узлов,
        начиная с последнего (индекс (n-2)//2) к корню.
        """
        for i in range(len(self._items) // 2 - 1, -1, -1):
            self.sift_down(i)

    # ------------------------------------------------------------- операции
    def peek(self) -> T:
        """Вернуть максимальный элемент (корень кучи) без удаления."""
        if not self._items:
            raise IndexError("куча пуста")
        return self._items[0]

    def push(self, item: T) -> None:
        """Добавить элемент в кучу (O(log n))."""
        self._items.append(item)
        self.sift_up(len(self._items) - 1)

    def pop(self) -> T:
        """Извлечь максимальный элемент из кучи (O(log n))."""
        if not self._items:
            raise IndexError("куча пуста")
        top = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            self.sift_down(0)
        return top

    def extend(self, items: Iterable[T]) -> None:
        """Добавить несколько элементов с последующим перестроением кучи (O(k))."""
        self._items.extend(items)
        self.build_heap()

    def is_max_heap(self) -> bool:
        """Проверить, что массив удовлетворяет свойству максимальной кучи."""
        size = len(self._items)
        for i in range(size // 2 - 1, -1, -1):
            left, right = self._left(i), self._right(i)
            if left < size and self._key(self._items[i]) < self._key(self._items[left]):
                return False
            if right < size and self._key(self._items[i]) < self._key(self._items[right]):
                return False
        return True

    # ----------------------------------------------------------------- вывод
    def levels(self) -> List[List[T]]:
        """Разбить массив кучи по уровням (уровень 0 - корень)."""
        levels: List[List[T]] = []
        start, width = 0, 1
        while start < len(self._items):
            levels.append(self._items[start:start + width])
            start += width
            width *= 2
        return levels


def heap_sort(items: Sequence[T], key: Callable[[T], object] | None = None) -> List[T]:
    """Сортировка кучей по неубыванию.

    Алгоритм (сортировка кучей, Виллеортс/Флойд):
        1. из исходного массива строится максимальная куча - O(n);
        2. максимум переносится в конец массива, куча уменьшается на 1;
        3. оставшаяся часть восстанавливается операцией sift_down - O(log n);
        4. повторять, пока в куче не останется один элемент.

    Итог: массив отсортирован по неубыванию.

    Сложность:
        построение кучи - O(n);
        основной цикл   - O(n log n);
        итого           - O(n log n), дополнительная память - O(1)
        (сортировка на месте).
    """
    key = key if key is not None else (lambda x: x)
    data = list(items)
    heap = BinaryMaxHeap(key=key, items=data)

    result: List[T] = []
    while len(heap) > 0:
        result.append(heap.pop())
    result.reverse()
    return result


def heap_sort_desc(items: Sequence[T], key: Callable[[T], object] | None = None) -> List[T]:
    """Сортировка кучей по невозрастанию (максимальный элемент первым)."""
    return list(reversed(heap_sort(items, key)))


# ----------------------------------------------------------------------
# Функции этапов 5 и 6 технического задания
#
# Задание требует свободных функций над обычным массивом:
# sift_down(data, heap_size, index), build_max_heap(data),
# is_max_heap(data), heap_sort(data).
# Сравнение заявок - по ключу (priority, id): при равных приоритетах
# большей считается заявка с большим идентификатором.
# ----------------------------------------------------------------------


def request_key(request: object) -> tuple[int, int]:
    """Ключ сравнения заявок: (приоритет, идентификатор)."""
    return (request.priority, request.id)  # type: ignore[attr-defined]


def sift_down(data: List[object], heap_size: int, index: int) -> None:
    """Опустить элемент с позиции index вниз до восстановления свойства кучи.

    Работает с обычным массивом: левый потомок - 2i + 1, правый - 2i + 2,
    родитель - (i - 1) // 2. Сравнение идёт по ключу (priority, id).
    """
    while True:
        left = 2 * index + 1
        right = 2 * index + 2
        largest = index
        if left < heap_size and request_key(data[left]) > request_key(data[largest]):
            largest = left
        if right < heap_size and request_key(data[right]) > request_key(data[largest]):
            largest = right
        if largest == index:
            return
        data[index], data[largest] = data[largest], data[index]
        index = largest


def build_max_heap(data: List[object]) -> List[object]:
    """Построить максимальную кучу снизу вверх, начиная с len(data) // 2 - 1.

    Возвращает тот же массив - куча строится на месте.
    """
    for index in range(len(data) // 2 - 1, -1, -1):
        sift_down(data, len(data), index)
    return data


def is_max_heap(data: Sequence[object]) -> bool:
    """Проверить, что массив удовлетворяет свойству максимальной кучи."""
    size = len(data)
    for index in range(size // 2 - 1, -1, -1):
        left = 2 * index + 1
        right = 2 * index + 2
        if left < size and request_key(data[left]) > request_key(data[index]):
            return False
        if right < size and request_key(data[right]) > request_key(data[index]):
            return False
    return True


def heap_sort_in_place(data: List[object]) -> List[object]:
    """Сортировка кучей внутри переданного массива.

    1. Строится максимальная куча.
    2. Корневой элемент меняется с последним элементом кучи.
    3. Размер кучи уменьшается на 1.
    4. Свойство кучи восстанавливается операцией sift_down.
    5. Повторять, пока все элементы не окажутся на своих местах.

    Второй массив размера n не создаётся: сортировка идёт на месте.
    Итог - элементы упорядочены по неубыванию ключа (priority, id).
    """
    build_max_heap(data)
    size = len(data)
    for end in range(size - 1, 0, -1):
        data[0], data[end] = data[end], data[0]
        sift_down(data, end, 0)
    return data
