"""Задача 3: маршрут минимального веса по полю с числами.

Условие задачи: дано прямоугольное поле размером n*m клеток. Можно совершать
шаги длиной в одну клетку вправо, вниз или по диагонали вправо-вниз. В каждой
клетке записано некоторое натуральное число. Необходимо попасть из верхней
левой клетки в правую нижнюю. Вес маршрута вычисляется как сумма чисел со
всех посещённых клеток; требуется найти маршрут с минимальным весом.

Реализовано:
    * динамика cost[i][j] = value[i][j] + min(cost[i-1][j], cost[i][j-1],
      cost[i-1][j-1]) с корректной обработкой первой строки и первого столбца;
    * вариант с мемоизацией;
    * восстановление маршрута минимального веса по таблице предков;
    * опция include_endpoints: считать ли в сумму значения стартовой и
      конечной клеток (по умолчанию - считать, как в условии задачи);
    * эталонный полный перебор всех маршрутов (только для малых полей).

Клетки нумеруются с нуля: (0, 0) - верхняя левая, (n - 1, m - 1) - нижняя правая.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
Grid = Sequence[Sequence[int]]


# --------------------------------------------------------------- проверки ввода
def _check_grid(grid: Grid) -> Tuple[int, int]:
    """Проверить, что поле непустое и прямоугольное; вернуть его размеры."""
    if not grid or not grid[0]:
        raise ValueError("поле должно быть непустым")
    width = len(grid[0])
    for row in grid:
        if len(row) != width:
            raise ValueError("поле должно быть прямоугольным")
    return len(grid), width


# ------------------------------------------------------------------ динамика
def build_cost_table(grid: Grid, include_endpoints: bool = True) -> List[List[int]]:
    """Построить таблицу минимальных весов cost[i][j].

    Формула перехода: cost[i][j] = value[i][j] + min(cost[i-1][j], cost[i][j-1],
    cost[i-1][j-1]). Для первой строки и первого столбца учитываются только
    существующие переходы (сверху и слева).

    База: cost[0][0] = value[0][0] - вес стартовой клетки.

    Про параметр include_endpoints:
        * True  - сумма включает значения всех посещённых клеток, в том числе
          стартовой и конечной (как в условии задачи);
        * False - значение стартовой клетки в сумму не входит (база равна 0),
          а значение конечной клетки вычитается из ответа; в поле 1 x 1
          единственная клетка исключается один раз.

    Returns:
        Таблица размера n x m; ответ задачи - элемент cost[n-1][m-1]
        (с поправкой на конечную клетку при include_endpoints=False).
    """
    n, m = _check_grid(grid)
    cost = [[0] * m for _ in range(n)]

    for i in range(n):
        for j in range(m):
            if i == 0 and j == 0:
                # Стартовая клетка: её вес входит в сумму по условию задачи.
                cost[0][0] = grid[0][0] if include_endpoints else 0
                continue

            best: Optional[int] = None
            if i > 0:  # шаг сверху (вниз)
                best = cost[i - 1][j]
            if j > 0:  # шаг слева (вправо)
                candidate = cost[i][j - 1]
                best = candidate if best is None or candidate < best else best
            if i > 0 and j > 0:  # шаг по диагонали
                candidate = cost[i - 1][j - 1]
                best = candidate if best is None or candidate < best else best

            cost[i][j] = grid[i][j] + (best or 0)
    return cost


def min_path_cost(grid: Grid, include_endpoints: bool = True) -> int:
    """Минимальный вес маршрута из (0, 0) в (n - 1, m - 1).

    Args:
        grid: поле с натуральными числами.
        include_endpoints: True - вес включает стартовую и конечную клетки;
            False - вес без учёта этих двух клеток.

    Сложность: O(n * m) по времени и O(n * m) по памяти.
    """
    n, m = _check_grid(grid)
    table = build_cost_table(grid, include_endpoints=include_endpoints)
    total = table[n - 1][m - 1]
    if not include_endpoints:
        # Конечная клетка тоже не входит в сумму (в поле 1 x 1 она совпадает
        # со стартовой и уже исключена базой).
        if (n - 1, m - 1) != (0, 0):
            total -= grid[n - 1][m - 1]
    return total


def min_path_cost_memo(grid: Grid, include_endpoints: bool = True) -> int:
    """Минимальный вес маршрута, вычисленный рекурсией с мемоизацией.

    Та же рекуррентная формула, что и в итеративной таблице, но значения
    клеток запоминаются в словаре memo, поэтому каждая клетка считается
    ровно один раз.

    Сложность: O(n * m) по времени, O(n * m) по памяти.
    """
    n, m = _check_grid(grid)
    memo: Dict[Cell, int] = {}

    def best(i: int, j: int) -> int:
        if i == 0 and j == 0:
            return grid[0][0] if include_endpoints else 0
        key = (i, j)
        cached = memo.get(key)
        if cached is not None:
            return cached

        candidates: List[int] = []
        if i > 0:
            candidates.append(best(i - 1, j))
        if j > 0:
            candidates.append(best(i, j - 1))
        if i > 0 and j > 0:
            candidates.append(best(i - 1, j - 1))

        value = grid[i][j] + min(candidates)
        memo[key] = value
        return value

    total = best(n - 1, m - 1)
    if not include_endpoints and (n - 1, m - 1) != (0, 0):
        total -= grid[n - 1][m - 1]
    return total


# --------------------------------------------------- восстановление маршрута
def restore_min_path(
    grid: Grid, include_endpoints: bool = True
) -> Tuple[List[Cell], int]:
    """Восстановить маршрут минимального веса и его вес.

    Ход восстановления: от финиша к старту выбирается соседняя клетка с
    минимальным значением cost; при равенстве предпочтение отдаётся шагу
    «сверху», затем «слева», затем «по диагонали».

    Args:
        grid: поле с натуральными числами.
        include_endpoints: соглашение по учёту стартовой и конечной клеток
            (то же, что и в min_path_cost).

    Returns:
        Кортеж (маршрут, вес маршрута). Маршрут - список клеток от старта
        к финишу включительно; вес вычисляется по соглашению include_endpoints.
    """
    n, m = _check_grid(grid)
    cost = build_cost_table(grid, include_endpoints=include_endpoints)

    # Таблица предков: parent[i][j] - клетка, из которой сделан последний шаг.
    parent: List[List[Optional[Cell]]] = [[None] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            if i == 0 and j == 0:
                continue
            best_value: Optional[int] = None
            best_cell: Optional[Cell] = None
            for candidate_cell, candidate_value in (
                ((i - 1, j), cost[i - 1][j] if i > 0 else None),
                ((i, j - 1), cost[i][j - 1] if j > 0 else None),
                ((i - 1, j - 1), cost[i - 1][j - 1] if i > 0 and j > 0 else None),
            ):
                if candidate_value is None:
                    continue
                if best_value is None or candidate_value < best_value:
                    best_value = candidate_value
                    best_cell = candidate_cell
            parent[i][j] = best_cell

    route: List[Cell] = [(n - 1, m - 1)]
    i, j = n - 1, m - 1
    while (i, j) != (0, 0):
        step = parent[i][j]
        if step is None:  # защита от ошибки в логике (недостижимо)
            raise RuntimeError("не удалось восстановить предка клетки")
        i, j = step
        route.append((i, j))
    route.reverse()

    weight = path_weight(grid, route)
    if not include_endpoints:
        excluded = grid[0][0]
        if (n - 1, m - 1) != (0, 0):
            excluded += grid[n - 1][m - 1]
        weight -= excluded
    return route, weight


def path_weight(grid: Grid, path: List[Cell]) -> int:
    """Полный вес маршрута: сумма значений всех посещённых клеток."""
    return sum(grid[i][j] for i, j in path)


def min_path_cost_bruteforce(grid: Grid, include_endpoints: bool = True) -> int:
    """Эталонный полный перебор всех маршрутов поля.

    Перебираются все допустимые маршруты (вправо, вниз, по диагонали) и
    выбирается маршрут с минимальной суммой. Число маршрутов растёт
    экспоненциально, поэтому функция применима только к маленьким полям.
    """
    n, m = _check_grid(grid)
    best_total: Optional[int] = None

    def go(i: int, j: int, acc: int) -> None:
        nonlocal best_total
        if i == n - 1 and j == m - 1:
            total = acc + grid[i][j]
            if best_total is None or total < best_total:
                best_total = total
            return
        if j + 1 < m:
            go(i, j + 1, acc + grid[i][j])
        if i + 1 < n:
            go(i + 1, j, acc + grid[i][j])
        if i + 1 < n and j + 1 < m:
            go(i + 1, j + 1, acc + grid[i][j])

    go(0, 0, 0)
    total = best_total or 0
    if not include_endpoints:
        excluded = grid[0][0]
        if (n - 1, m - 1) != (0, 0):
            excluded += grid[n - 1][m - 1]
        total -= excluded
    return total


def format_path(path: List[Cell]) -> str:
    """Представить маршрут строкой: «(0,0) -> (1,1) -> (2,1)»."""
    return " -> ".join(f"({i},{j})" for i, j in path)
