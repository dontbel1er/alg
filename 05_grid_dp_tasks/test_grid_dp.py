"""Автотесты задания «Задачи 2 и 3: динамическое программирование по полю».

Запуск:  python -m unittest -v test_grid_dp

Проверяются:
    * задача 2: совпадение динамики, мемоизации, обратной заливки, комбинаторной
      формулы C(n + m - 2, n - 1) и полного перебора на разных размерах;
    * задача 2: вырожденные размеры (1 x 1, 1 x m, n x 1);
    * задача 2: ограничение по модулю и восстановление конкретного пути;
    * задача 3: корректность минимального веса по эталонному перебору всех
      маршрутов, вес восстановленного маршрута, допустимость шагов маршрута;
    * задача 3: опция include_endpoints.
"""

from __future__ import annotations

import sys
import unittest
from math import comb
from typing import List, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):  # unittest пишет отчёт в stderr
    sys.stderr.reconfigure(encoding="utf-8")

from task2_paths import (
    MOD_DEFAULT,
    build_dp_table,
    count_paths_bottom_up,
    count_paths_bruteforce,
    count_paths_dp,
    count_paths_formula,
    count_paths_memo,
    restore_one_path,
)
from task3_min_path import (
    build_cost_table,
    min_path_cost,
    min_path_cost_bruteforce,
    min_path_cost_memo,
    path_weight,
    restore_min_path,
)

Cell = Tuple[int, int]


# ------------------------------------------------------------- задача 2: тесты
class TestTask2Counts(unittest.TestCase):
    """Число путей: динамика, мемоизация, формула и перебор должны совпадать."""

    SIZES = [(1, 1), (1, 2), (2, 1), (2, 2), (3, 3), (3, 5), (4, 4), (4, 6), (5, 5), (6, 3)]

    def test_all_methods_agree(self) -> None:
        """Динамика, обратная заливка, мемоизация, формула и перебор равны."""
        for n, m in self.SIZES:
            with self.subTest(n=n, m=m):
                expected = count_paths_formula(n, m)
                self.assertEqual(count_paths_dp(n, m), expected)
                self.assertEqual(count_paths_bottom_up(n, m), expected)
                self.assertEqual(count_paths_memo(n, m), expected)
                self.assertEqual(count_paths_bruteforce(n, m), expected)

    def test_known_values(self) -> None:
        """Отдельные значения, посчитанные вручную."""
        self.assertEqual(count_paths_dp(1, 1), 1)
        self.assertEqual(count_paths_dp(3, 3), 6)
        self.assertEqual(count_paths_dp(4, 6), 56)
        self.assertEqual(count_paths_dp(5, 5), 70)

    def test_formula_matches_binomial(self) -> None:
        """Формула совпадает с биномиальным коэффициентом C(n+m-2, n-1)."""
        for n, m in self.SIZES:
            with self.subTest(n=n, m=m):
                self.assertEqual(count_paths_formula(n, m), comb(n + m - 2, n - 1))

    def test_degenerate_shapes(self) -> None:
        """Поле 1 x 1, 1 x m и n x 1: путь ровно один."""
        for n, m in ((1, 1), (1, 7), (7, 1)):
            with self.subTest(n=n, m=m):
                self.assertEqual(count_paths_dp(n, m), 1)
                self.assertEqual(count_paths_memo(n, m), 1)
                self.assertEqual(count_paths_bottom_up(n, m), 1)
                self.assertEqual(count_paths_bruteforce(n, m), 1)
                self.assertEqual(count_paths_formula(n, m), 1)

    def test_table_structure(self) -> None:
        """Таблица динамики заполнена по формуле dp[i][j] = dp[i-1][j] + dp[i][j-1]."""
        n, m = 4, 5
        table = build_dp_table(n, m)
        self.assertEqual(len(table), n)
        self.assertEqual(len(table[0]), m)
        self.assertEqual(table[0][0], 1)
        for i in range(n):
            for j in range(m):
                if i == 0 and j == 0:
                    continue
                expected = 0
                if i > 0:
                    expected += table[i - 1][j]
                if j > 0:
                    expected += table[i][j - 1]
                self.assertEqual(table[i][j], expected)

    def test_modulo(self) -> None:
        """Ответ по модулю совпадает с точной формулой, взятым по модулю."""
        for n, m in ((10, 10), (30, 40), (50, 50)):
            with self.subTest(n=n, m=m):
                expected = count_paths_formula(n, m) % MOD_DEFAULT
                self.assertEqual(count_paths_dp(n, m, mod=MOD_DEFAULT), expected)
                self.assertEqual(count_paths_bottom_up(n, m, mod=MOD_DEFAULT), expected)
                self.assertEqual(count_paths_memo(n, m, mod=MOD_DEFAULT), expected)

    def test_modulo_reduces_large_numbers(self) -> None:
        """Для большого поля остаток по модулю меньше самого модуля."""
        value = count_paths_dp(500, 500, mod=MOD_DEFAULT)
        self.assertTrue(0 <= value < MOD_DEFAULT)

    def test_invalid_size(self) -> None:
        """Нулевые размеры поля отвергаются."""
        with self.assertRaises(ValueError):
            count_paths_dp(0, 5)
        with self.assertRaises(ValueError):
            count_paths_dp(5, 0)

    def test_restore_path_is_valid(self) -> None:
        """Восстановленный путь идёт из (0,0) в (n-1,m-1) шагами вправо/вниз."""
        for n, m in ((1, 1), (1, 5), (5, 1), (4, 6), (6, 4)):
            with self.subTest(n=n, m=m):
                path = restore_one_path(n, m)
                self.assertEqual(path[0], (0, 0))
                self.assertEqual(path[-1], (n - 1, m - 1))
                self.assertEqual(len(path), n + m - 1)
                for (i1, j1), (i2, j2) in zip(path, path[1:]):
                    self.assertIn((i2 - i1, j2 - j1), ((1, 0), (0, 1)))

    def test_restore_path_length_is_minimal(self) -> None:
        """Любой путь содержит ровно n - 1 шагов вниз и m - 1 шагов вправо."""
        n, m = 5, 3
        path = restore_one_path(n, m)
        downs = sum(1 for a, b in zip(path, path[1:]) if a[0] != b[0])
        rights = sum(1 for a, b in zip(path, path[1:]) if a[1] != b[1])
        self.assertEqual(downs, n - 1)
        self.assertEqual(rights, m - 1)


# ------------------------------------------------------------- задача 3: тесты
def brute_force_all_routes(
    grid: Sequence[Sequence[int]], i: int = 0, j: int = 0
) -> List[int]:
    """Эталон: список весов ВСЕХ маршрутов из (0, 0) в (n-1, m-1).

    Возвращает сумму значений всех посещённых клеток для каждого маршрута.
    Используется как независимый источник истины в тестах.
    """
    n = len(grid)
    m = len(grid[0])
    if i == n - 1 and j == m - 1:
        return [grid[i][j]]
    routes: List[int] = []
    if j + 1 < m:
        routes.extend(grid[i][j] + tail for tail in brute_force_all_routes(grid, i, j + 1))
    if i + 1 < n:
        routes.extend(grid[i][j] + tail for tail in brute_force_all_routes(grid, i + 1, j))
    if i + 1 < n and j + 1 < m:
        routes.extend(
            grid[i][j] + tail for tail in brute_force_all_routes(grid, i + 1, j + 1)
        )
    return routes


class TestTask3MinPath(unittest.TestCase):
    """Минимальный вес маршрута и его восстановление."""

    GRIDS = [
        [[1]],
        [[1, 2], [3, 4]],
        [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
        [[5, 1, 9], [2, 8, 3], [7, 4, 6]],
        [[4, 7, 3, 9, 2], [6, 5, 1, 8, 4], [3, 2, 9, 2, 7],
         [8, 1, 4, 6, 5], [5, 9, 2, 3, 1]],
    ]

    def test_matches_full_enumeration(self) -> None:
        """Динамика находит тот же минимум, что и перебор всех маршрутов."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                routes = brute_force_all_routes(grid)
                self.assertEqual(min(routes), min_path_cost(grid))
                self.assertEqual(min(routes), min_path_cost_bruteforce(grid))
                self.assertEqual(min(routes), min_path_cost_memo(grid))

    def test_memo_equals_iterative(self) -> None:
        """Рекурсия с мемоизацией совпадает с итеративной таблицей."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                self.assertEqual(min_path_cost_memo(grid), min_path_cost(grid))

    def test_table_structure(self) -> None:
        """Таблица заполнена по формуле cost[i][j] = value + min(сверху, слева, диаг.)."""
        grid = self.GRIDS[3]
        cost = build_cost_table(grid)
        n = len(grid)
        m = len(grid[0])
        self.assertEqual(cost[0][0], grid[0][0])
        for i in range(n):
            for j in range(m):
                if i == 0 and j == 0:
                    continue
                candidates = []
                if i > 0:
                    candidates.append(cost[i - 1][j])
                if j > 0:
                    candidates.append(cost[i][j - 1])
                if i > 0 and j > 0:
                    candidates.append(cost[i - 1][j - 1])
                self.assertEqual(cost[i][j], grid[i][j] + min(candidates))

    def test_restored_path_weight_equals_dp(self) -> None:
        """Вес восстановленного маршрута равен значению динамики."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                path, weight = restore_min_path(grid)
                self.assertEqual(weight, min_path_cost(grid))
                self.assertEqual(path_weight(grid, path), weight)

    def test_restored_path_steps_are_allowed(self) -> None:
        """Каждый шаг маршрута - вправо, вниз или по диагонали вправо-вниз."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                path, _ = restore_min_path(grid)
                n = len(grid)
                m = len(grid[0])
                self.assertEqual(path[0], (0, 0))
                self.assertEqual(path[-1], (n - 1, m - 1))
                for (i1, j1), (i2, j2) in zip(path, path[1:]):
                    self.assertIn((i2 - i1, j2 - j1), ((1, 0), (0, 1), (1, 1)))

    def test_restored_path_has_minimal_weight_among_routes(self) -> None:
        """Вес восстановленного маршрута минимален среди всех маршрутов."""
        grid = self.GRIDS[3]
        path, weight = restore_min_path(grid)
        self.assertEqual(weight, min(brute_force_all_routes(grid)))

    def test_include_endpoints_option(self) -> None:
        """Опция include_endpoints меняет ответ ровно на вес крайних клеток."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                n = len(grid)
                m = len(grid[0])
                with_endpoints = min_path_cost(grid, include_endpoints=True)
                without_endpoints = min_path_cost(grid, include_endpoints=False)
                if (n - 1, m - 1) == (0, 0):
                    # Поле 1 x 1: единственная клетка исключается один раз.
                    self.assertEqual(without_endpoints, 0)
                    self.assertEqual(with_endpoints, grid[0][0])
                else:
                    self.assertEqual(
                        with_endpoints - without_endpoints,
                        grid[0][0] + grid[n - 1][m - 1],
                    )
                # Тот же маршрут минимизирует обе версии веса.
                self.assertEqual(
                    restore_min_path(grid, True)[0],
                    restore_min_path(grid, False)[0],
                )

    def test_include_endpoints_matches_bruteforce(self) -> None:
        """Перебор и динамика согласованы при обоих значениях опции."""
        for grid in self.GRIDS:
            with self.subTest(grid=grid):
                self.assertEqual(
                    min_path_cost(grid, include_endpoints=False),
                    min_path_cost_bruteforce(grid, include_endpoints=False),
                )
                self.assertEqual(
                    min_path_cost_memo(grid, include_endpoints=False),
                    min_path_cost(grid, include_endpoints=False),
                )

    def test_empty_grid_rejected(self) -> None:
        """Пустое поле и поле неправильной формы отвергаются."""
        with self.assertRaises(ValueError):
            min_path_cost([])
        with self.assertRaises(ValueError):
            min_path_cost([[1, 2], [3]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
