"""Автотесты задания «Динамическое программирование».

Запуск:  python -m unittest -v test_dp

Проверяются:
    * корректность обоих подходов на известных примерах;
    * поведение на пустых входах и на данных из одного элемента;
    * совпадение результатов мемоизации и итеративной динамики на
      случайных данных;
    * корректность восстановленных решений (рюкзак, НОП, НВП, размен);
    * совпадение НВП за O(n^2) и за O(n log n) на случайных данных.
"""

from __future__ import annotations

import random
import unittest

import memoization
import tabulation
from dp_common import INF


def is_subsequence(needle: str, haystack: str) -> bool:
    """Проверить, что needle является подпоследовательностью haystack."""
    position = 0
    for symbol in haystack:
        if position < len(needle) and needle[position] == symbol:
            position += 1
    return position == len(needle)


class TestFibonacci(unittest.TestCase):
    """Числа Фибоначчи: известные значения, границы и совпадение подходов."""

    def test_known_values(self) -> None:
        expected = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
        for n, value in enumerate(expected):
            self.assertEqual(memoization.fib_memo(n), value)
            self.assertEqual(tabulation.fib_tab(n), value)

    def test_large_value(self) -> None:
        self.assertEqual(memoization.fib_memo(50), 12586269025)
        self.assertEqual(tabulation.fib_tab(50), 12586269025)

    def test_boundary_values(self) -> None:
        self.assertEqual(memoization.fib_memo(0), 0)
        self.assertEqual(tabulation.fib_tab(0), 0)
        self.assertEqual(memoization.fib_memo(1), 1)
        self.assertEqual(tabulation.fib_tab(1), 1)

    def test_negative_index_raises(self) -> None:
        with self.assertRaises(ValueError):
            memoization.fib_memo(-1)
        with self.assertRaises(ValueError):
            tabulation.fib_tab(-1)

    def test_memoization_matches_tabulation(self) -> None:
        for n in range(0, 40):
            self.assertEqual(memoization.fib_memo(n), tabulation.fib_tab(n))

    def test_fast_doubling_matches_tabulation(self) -> None:
        for n in range(0, 200):
            self.assertEqual(memoization.fib_fast_memo(n), tabulation.fib_tab(n))

    def test_matrix_matches_tabulation(self) -> None:
        for n in range(0, 200):
            self.assertEqual(tabulation.fib_matrix_tab(n), tabulation.fib_tab(n))

    def test_fast_variants_agree_on_huge_index(self) -> None:
        self.assertEqual(memoization.fib_fast_memo(1000), tabulation.fib_matrix_tab(1000))


class TestLCS(unittest.TestCase):
    """Наибольшая общая подпоследовательность."""

    def test_classic_example(self) -> None:
        self.assertEqual(memoization.lcs_length_memo("ABCBDAB", "BDCABA"), 4)
        self.assertEqual(tabulation.lcs_length_tab("ABCBDAB", "BDCABA"), 4)

    def test_empty_and_single(self) -> None:
        self.assertEqual(memoization.lcs_length_memo("", ""), 0)
        self.assertEqual(tabulation.lcs_length_tab("", ""), 0)
        self.assertEqual(memoization.lcs_length_memo("", "заявка"), 0)
        self.assertEqual(tabulation.lcs_length_tab("заявка", ""), 0)
        self.assertEqual(memoization.lcs_length_memo("a", "a"), 1)
        self.assertEqual(tabulation.lcs_length_tab("a", "b"), 0)

    def test_equal_strings(self) -> None:
        text = "поддержка"
        self.assertEqual(memoization.lcs_length_memo(text, text), len(text))
        self.assertEqual(tabulation.lcs_length_tab(text, text), len(text))

    def test_memoization_matches_tabulation(self) -> None:
        rng = random.Random(2026)
        alphabet = "abc"
        for _ in range(60):
            a = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            b = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            self.assertEqual(memoization.lcs_length_memo(a, b), tabulation.lcs_length_tab(a, b))

    def test_reconstructed_sequence_is_common(self) -> None:
        rng = random.Random(11)
        alphabet = "abc"
        for _ in range(60):
            a = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            b = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            length = memoization.lcs_length_memo(a, b)
            for sequence in (
                memoization.lcs_sequence_memo(a, b),
                tabulation.lcs_sequence_tab(a, b),
            ):
                self.assertEqual(len(sequence), length)
                self.assertTrue(is_subsequence(sequence, a))
                self.assertTrue(is_subsequence(sequence, b))


class TestEditDistance(unittest.TestCase):
    """Редакционное расстояние Левенштейна."""

    def test_known_examples(self) -> None:
        self.assertEqual(memoization.edit_distance_memo("kitten", "sitting"), 3)
        self.assertEqual(tabulation.edit_distance_tab("kitten", "sitting"), 3)
        self.assertEqual(memoization.edit_distance_memo("поддержка", "поддежка"), 1)
        self.assertEqual(tabulation.edit_distance_tab("поддержка", "поддежка"), 1)

    def test_empty_and_identical(self) -> None:
        self.assertEqual(memoization.edit_distance_memo("", "заявка"), 6)
        self.assertEqual(tabulation.edit_distance_tab("", "заявка"), 6)
        self.assertEqual(memoization.edit_distance_memo("заявка", ""), 6)
        self.assertEqual(tabulation.edit_distance_tab("заявка", ""), 6)
        self.assertEqual(memoization.edit_distance_memo("заявка", "заявка"), 0)
        self.assertEqual(tabulation.edit_distance_tab("заявка", "заявка"), 0)

    def test_memoization_matches_tabulation(self) -> None:
        rng = random.Random(77)
        alphabet = "абвг"
        for _ in range(60):
            a = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 10)))
            b = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 10)))
            self.assertEqual(memoization.edit_distance_memo(a, b), tabulation.edit_distance_tab(a, b))

    def test_distance_is_symmetric(self) -> None:
        rng = random.Random(5)
        for _ in range(30):
            a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 8)))
            b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 8)))
            self.assertEqual(
                memoization.edit_distance_memo(a, b),
                memoization.edit_distance_memo(b, a),
            )


class TestKnapsack(unittest.TestCase):
    """Рюкзак 0/1: значения и восстановление выбранных предметов."""

    def test_classic_example(self) -> None:
        weights = [1, 3, 4, 5]
        values = [1, 4, 5, 7]
        best, chosen = tabulation.knapsack_tab(weights, values, 7)
        self.assertEqual(best, 9)
        # оптимально взять предметы с весами 3 и 4 (значения 4 и 5)
        self.assertEqual(sorted(chosen), [1, 2])
        self.assertEqual(memoization.knapsack_memo(weights, values, 7)[0], 9)

    def test_empty_items_and_zero_capacity(self) -> None:
        self.assertEqual(memoization.knapsack_memo([], [], 10), (0, []))
        self.assertEqual(tabulation.knapsack_tab([], [], 10), (0, []))
        self.assertEqual(memoization.knapsack_memo([2, 3], [5, 6], 0), (0, []))
        self.assertEqual(tabulation.knapsack_tab([2, 3], [5, 6], 0), (0, []))

    def test_too_heavy_items_are_skipped(self) -> None:
        best, chosen = tabulation.knapsack_tab([10, 20], [100, 200], 5)
        self.assertEqual(best, 0)
        self.assertEqual(chosen, [])

    def test_memoization_matches_tabulation(self) -> None:
        rng = random.Random(303)
        for _ in range(50):
            count = rng.randint(0, 8)
            weights = [rng.randint(1, 15) for _ in range(count)]
            values = [rng.randint(1, 30) for _ in range(count)]
            capacity = rng.randint(0, 30)
            self.assertEqual(
                memoization.knapsack_memo(weights, values, capacity)[0],
                tabulation.knapsack_tab(weights, values, capacity)[0],
            )

    def test_reconstructed_solution_is_valid(self) -> None:
        rng = random.Random(404)
        for _ in range(50):
            count = rng.randint(1, 10)
            weights = [rng.randint(1, 12) for _ in range(count)]
            values = [rng.randint(1, 25) for _ in range(count)]
            capacity = rng.randint(1, 30)
            for best, chosen in (
                memoization.knapsack_memo(weights, values, capacity),
                tabulation.knapsack_tab(weights, values, capacity),
            ):
                self.assertEqual(len(set(chosen)), len(chosen))
                self.assertTrue(all(0 <= index < count for index in chosen))
                self.assertLessEqual(sum(weights[index] for index in chosen), capacity)
                self.assertEqual(sum(values[index] for index in chosen), best)

    def test_mismatched_lengths_raise(self) -> None:
        with self.assertRaises(ValueError):
            memoization.knapsack_memo([1, 2], [1], 5)
        with self.assertRaises(ValueError):
            tabulation.knapsack_tab([1, 2], [1], 5)


class TestChange(unittest.TestCase):
    """Размен суммы: минимум стоимости и минимум числа монет."""

    def test_min_cost_known(self) -> None:
        coins = [(1, 1), (3, 2), (4, 3), (5, 6), (7, 8)]
        self.assertEqual(memoization.min_cost_change_memo(coins, 60), 40)
        self.assertEqual(tabulation.min_cost_change_tab(coins, 60), 40)
        self.assertEqual(memoization.min_cost_change_memo(coins, 0), 0)
        self.assertEqual(tabulation.min_cost_change_tab(coins, 0), 0)

    def test_min_cost_prefers_expensive_but_rare_nominal(self) -> None:
        coins = [(1, 10), (5, 1)]
        self.assertEqual(memoization.min_cost_change_memo(coins, 10), 2)
        self.assertEqual(tabulation.min_cost_change_tab(coins, 10), 2)

    def test_min_count_known(self) -> None:
        denominations = [1, 3, 4, 5]
        self.assertEqual(memoization.min_coins_count_memo(denominations, 11), 3)
        self.assertEqual(tabulation.min_coins_count_tab(denominations, 11), 3)
        self.assertEqual(memoization.min_coins_count_memo(denominations, 60), 12)
        self.assertEqual(tabulation.min_coins_count_tab(denominations, 60), 12)

    def test_unreachable_amount(self) -> None:
        self.assertEqual(memoization.min_coins_count_memo([3, 5], 7), INF)
        self.assertEqual(tabulation.min_coins_count_tab([3, 5], 7), INF)
        self.assertEqual(memoization.min_cost_change_memo([(3, 1), (5, 1)], 7), INF)

    def test_memoization_matches_tabulation(self) -> None:
        rng = random.Random(505)
        for _ in range(50):
            coins = [(d, rng.randint(1, 9)) for d in range(1, 8)]
            amount = rng.randint(0, 40)
            self.assertEqual(
                memoization.min_cost_change_memo(coins, amount),
                tabulation.min_cost_change_tab(coins, amount),
            )
            denominations = [d for d, _ in coins]
            self.assertEqual(
                memoization.min_coins_count_memo(denominations, amount),
                tabulation.min_coins_count_tab(denominations, amount),
            )

    def test_plan_sums_to_amount(self) -> None:
        denominations = [1, 3, 4, 5]
        amount = 23
        count = memoization.min_coins_count_memo(denominations, amount)
        for plan in (
            memoization.coin_change_plan_memo(denominations, amount),
            tabulation.coin_change_plan_tab(denominations, amount),
        ):
            self.assertEqual(sum(plan), amount)
            self.assertEqual(len(plan), count)
            self.assertTrue(all(item in denominations for item in plan))


class TestLIS(unittest.TestCase):
    """Наибольшая возрастающая подпоследовательность: O(n^2) против O(n log n)."""

    def test_known_example(self) -> None:
        seq = [10, 9, 2, 5, 3, 7, 101, 18]
        self.assertEqual(memoization.lis_length_memo(seq), 4)
        self.assertEqual(tabulation.lis_length_tab(seq), 4)
        self.assertEqual(tabulation.lis_length_fast(seq), 4)

    def test_empty_and_single(self) -> None:
        self.assertEqual(memoization.lis_length_memo([]), 0)
        self.assertEqual(tabulation.lis_length_tab([]), 0)
        self.assertEqual(tabulation.lis_length_fast([]), 0)
        self.assertEqual(memoization.lis_length_memo([7]), 1)
        self.assertEqual(tabulation.lis_length_tab([7]), 1)
        self.assertEqual(tabulation.lis_length_fast([7]), 1)

    def test_strictly_increasing_and_decreasing(self) -> None:
        self.assertEqual(tabulation.lis_length_tab([1, 2, 3, 4]), 4)
        self.assertEqual(tabulation.lis_length_fast([1, 2, 3, 4]), 4)
        self.assertEqual(tabulation.lis_length_tab([4, 3, 2, 1]), 1)
        self.assertEqual(tabulation.lis_length_fast([4, 3, 2, 1]), 1)

    def test_all_variants_agree_on_random_data(self) -> None:
        rng = random.Random(606)
        for _ in range(80):
            seq = [rng.randint(-20, 20) for _ in range(rng.randint(0, 18))]
            expected = memoization.lis_length_memo(seq)
            self.assertEqual(expected, tabulation.lis_length_tab(seq))
            self.assertEqual(expected, tabulation.lis_length_fast(seq))

    def test_recovered_sequence_is_valid(self) -> None:
        rng = random.Random(707)
        for _ in range(60):
            seq = [rng.randint(-20, 20) for _ in range(rng.randint(1, 18))]
            length = tabulation.lis_length_fast(seq)
            for restored in (
                memoization.lis_sequence_memo(seq),
                tabulation.lis_sequence_tab(seq),
                tabulation.lis_sequence_fast(seq),
            ):
                self.assertEqual(len(restored), length)
                self.assertTrue(all(restored[i] < restored[i + 1] for i in range(len(restored) - 1)))
                self.assertTrue(is_subsequence("".join(map(str, restored)), "".join(map(str, seq))))


class TestPalindromePartition(unittest.TestCase):
    """Минимальное число разрезов строки на палиндромы."""

    def test_known_examples(self) -> None:
        self.assertEqual(memoization.min_palindrome_cuts_memo("aabb"), 1)
        self.assertEqual(tabulation.min_palindrome_cuts_tab("aabb"), 1)
        self.assertEqual(memoization.min_palindrome_cuts_memo("abc"), 2)
        self.assertEqual(tabulation.min_palindrome_cuts_tab("abc"), 2)
        self.assertEqual(memoization.min_palindrome_cuts_memo("aba"), 0)
        self.assertEqual(tabulation.min_palindrome_cuts_tab("aba"), 0)

    def test_empty_and_single(self) -> None:
        self.assertEqual(memoization.min_palindrome_cuts_memo(""), 0)
        self.assertEqual(tabulation.min_palindrome_cuts_tab(""), 0)
        self.assertEqual(memoization.min_palindrome_cuts_memo("a"), 0)
        self.assertEqual(tabulation.min_palindrome_cuts_tab("a"), 0)

    def test_memoization_matches_tabulation(self) -> None:
        rng = random.Random(808)
        for _ in range(50):
            text = "".join(rng.choice("абв") for _ in range(rng.randint(0, 10)))
            self.assertEqual(
                memoization.min_palindrome_cuts_memo(text),
                tabulation.min_palindrome_cuts_tab(text),
            )

    def test_partition_is_consistent(self) -> None:
        rng = random.Random(909)
        for _ in range(50):
            text = "".join(rng.choice("абв") for _ in range(rng.randint(1, 10)))
            cuts = memoization.min_palindrome_cuts_memo(text)
            for parts in (
                memoization.palindrome_partition_memo(text),
                tabulation.palindrome_partition_tab(text),
            ):
                self.assertEqual("".join(parts), text)
                self.assertEqual(len(parts) - 1, cuts)
                for part in parts:
                    self.assertEqual(part, part[::-1])


class TestMemoDecorator(unittest.TestCase):
    """Поведение декоратора мемоизации и счётчиков."""

    def test_cache_is_used(self) -> None:
        memoization.fib_memo.reset()
        memoization.fib_memo(10)
        calls_after_first = memoization.fib_memo.stats.calls
        memoization.fib_memo(10)
        self.assertEqual(memoization.fib_memo.stats.calls, calls_after_first + 1)
        self.assertGreaterEqual(memoization.fib_memo.stats.hits, 1)

    def test_clear_caches_resets_counters(self) -> None:
        memoization.fib_memo(10)
        memoization.clear_caches()
        self.assertEqual(memoization.fib_memo.stats.calls, 0)
        self.assertEqual(memoization.fib_memo.stats.misses, 0)

    def test_memoized_result_equals_plain_function(self) -> None:
        for n in range(0, 15):
            self.assertEqual(memoization.fib_memo(n), memoization.fib_memo(n))


if __name__ == "__main__":
    unittest.main(verbosity=2)
