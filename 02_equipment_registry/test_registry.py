"""Автотесты задания «Реестр оборудования: от хеш-функции до открытой адресации».

Запуск:  python -m unittest -v test_registry
"""

from __future__ import annotations

import random
import unittest

from hash_functions import (
    HASH_FUNCTIONS,
    djb2,
    hash_key,
    knuth_hash,
    mix_hash,
    sdbm,
    simple_hash,
)
from hash_table import (
    TOMBSTONE,
    ChainingHashTable,
    HashTable,
    OpenAddressingHashTable,
)
from model import Equipment, STATUS_ISSUED, STATUS_OK, STATUS_REPAIR, make_sample_equipment

STRATEGIES: tuple[str, str, str] = ("linear", "quadratic", "double")


class TestModel(unittest.TestCase):
    """Проверки предметной модели."""

    def test_sample_size_and_uniqueness(self) -> None:
        # исходный набор из задания: 9 записей
        sample = make_sample_equipment()
        self.assertEqual(len(sample), 9)
        ids = [item.id for item in sample]
        self.assertEqual(len(set(ids)), len(ids), "инвентарные номера должны быть уникальны")

    def test_sample_matches_task(self) -> None:
        """Исходные записи совпадают с заданием."""
        sample = make_sample_equipment()
        self.assertEqual(
            [(item.id, item.name, item.room) for item in sample],
            [
                (26, "Проектор", "A-201"),
                (39, "3D-принтер", "A-305"),
                (52, "Осциллограф", "B-214"),
                (14, "Ноутбук", "A-108"),
                (27, "Маршрутизатор", "B-214"),
                (40, "Набор микроконтроллеров", "A-305"),
                (16, "Веб-камера", "A-108"),
                (29, "Графический планшет", "A-201"),
                (42, "Лазерный принтер", "A-108"),
            ],
        )

    def test_default_table_size_is_13(self) -> None:
        """Начальный размер таблицы по заданию - m = 13."""
        from hash_table import ChainingHashTable, OpenAddressingHashTable

        self.assertEqual(ChainingHashTable().table_size, 13)
        self.assertEqual(OpenAddressingHashTable().table_size, 13)

    def test_ids_are_not_sequential(self) -> None:
        ids = [item.id for item in make_sample_equipment()]
        self.assertNotEqual(ids, sorted(ids), "номера должны идти не по порядку")
        self.assertNotEqual(ids, list(range(1, len(ids) + 1)))

    def test_all_fields_filled(self) -> None:
        for item in make_sample_equipment():
            self.assertIsInstance(item.id, int)
            self.assertTrue(item.name)
            self.assertTrue(item.room)
            self.assertTrue(item.status)

    def test_equipment_str(self) -> None:
        item = Equipment(101, "Ноутбук", "Аудитория 201", STATUS_OK)
        self.assertIn("INV-0101", str(item))
        self.assertIn("Ноутбук", str(item))


class TestHashFunctions(unittest.TestCase):
    """Проверки хеш-функций."""

    def test_simple_hash_is_modulo(self) -> None:
        for key in (0, 1, 7, 101, 250, 99991):
            self.assertEqual(simple_hash(key, 16), key % 16)

    def test_hash_key_is_deterministic(self) -> None:
        for name in HASH_FUNCTIONS:
            first = [hash_key(key, 32, name) for key in range(100)]
            second = [hash_key(key, 32, name) for key in range(100)]
            self.assertEqual(first, second, f"функция {name} недетерминирована")

    def test_hash_key_range(self) -> None:
        for size in (1, 8, 16, 37, 64, 101):
            for name in HASH_FUNCTIONS:
                for key in range(0, 500, 7):
                    index = hash_key(key, size, name)
                    self.assertTrue(0 <= index < size, "адрес вне диапазона таблицы")

    def test_mixed_functions_differ_from_simple(self) -> None:
        # улучшенные функции не должны совпадать с простой на каждом ключе
        keys = list(range(100))
        simple = [simple_hash(key, 16) for key in keys]
        knuth = [knuth_hash(key, 16) for key in keys]
        mixed = [mix_hash(key, 16) for key in keys]
        self.assertNotEqual(simple, knuth)
        self.assertNotEqual(simple, mixed)
        self.assertNotEqual(knuth, mixed)

    def test_mix_spreads_keys_better_than_simple(self) -> None:
        keys = list(range(1, 65))
        size = 16
        simple_buckets = {simple_hash(key, size) for key in keys}
        mixed_buckets = {mix_hash(key, size) for key in keys}
        self.assertGreaterEqual(len(mixed_buckets), len(simple_buckets))

    def test_knuth_uses_high_bits(self) -> None:
        # у хеша Кнута младшие биты ключа не влияют на старшие разряды адреса
        self.assertNotEqual(knuth_hash(1, 16), knuth_hash(1 + 16, 16))

    def test_string_hashes(self) -> None:
        text = "Ноутбук Lenovo ThinkPad"
        self.assertEqual(djb2(text), djb2(text))
        self.assertEqual(sdbm(text), sdbm(text))
        self.assertNotEqual(djb2(text), sdbm(text))
        self.assertNotEqual(djb2(text), djb2(text + "!"))
        self.assertGreater(djb2(text), 0)
        self.assertGreater(sdbm(text), 0)

    def test_unknown_hash_function(self) -> None:
        with self.assertRaises(ValueError):
            hash_key(1, 16, "несуществующая")

    def test_invalid_table_size(self) -> None:
        with self.assertRaises(ValueError):
            hash_key(1, 0, "mix")


class TestChainingHashTable(unittest.TestCase):
    """Проверки метода цепочек."""

    def setUp(self) -> None:
        self.sample = make_sample_equipment()
        self.table = ChainingHashTable(table_size=16, hash_func="mix", max_load_factor=2.0)

    def test_interface(self) -> None:
        self.assertIsInstance(self.table, HashTable)

    def test_insert_and_search(self) -> None:
        for item in self.sample:
            self.assertTrue(self.table.insert(item))
        self.assertEqual(self.table.size, len(self.sample))
        for item in self.sample:
            found = self.table.search(item.id)
            self.assertIsNotNone(found)
            self.assertEqual(found, item)

    def test_search_missing_key(self) -> None:
        self.assertIsNone(self.table.search(999_999))

    def test_contains_and_len(self) -> None:
        for item in self.sample:
            self.table.insert(item)
        self.assertEqual(len(self.table), len(self.sample))
        self.assertIn(self.sample[0].id, self.table)
        self.assertNotIn(999_999, self.table)

    def test_remove(self) -> None:
        for item in self.sample:
            self.table.insert(item)
        target = self.sample[3]
        self.assertTrue(self.table.remove(target.id))
        self.assertIsNone(self.table.search(target.id))
        self.assertEqual(self.table.size, len(self.sample) - 1)
        self.assertFalse(self.table.remove(target.id), "повторное удаление должно возвращать False")

    def test_duplicate_insert_updates_record(self) -> None:
        self.assertTrue(self.table.insert(self.sample[0]))
        updated = Equipment(self.sample[0].id, "Новый ноутбук", "Аудитория 300", STATUS_REPAIR)
        self.assertFalse(self.table.insert(updated), "дубликат должен обновляться, а не добавляться")
        self.assertEqual(self.table.size, 1)
        self.assertEqual(self.table.search(self.sample[0].id), updated)

    def test_collisions_are_resolved_by_chains(self) -> None:
        # искусственная хеш-функция отправляет все ключи в нулевой бакет
        table = ChainingHashTable(table_size=4, hash_func=lambda key, size: 0, max_load_factor=100.0)
        for item in self.sample:
            table.insert(item)
        self.assertEqual(table.table_size, 4)
        self.assertEqual(table.size, len(self.sample))
        self.assertEqual(table.statistics()["максимальная длина цепочки"], len(self.sample))
        for item in self.sample:
            self.assertEqual(table.search(item.id), item)

    def test_remove_from_middle_of_chain(self) -> None:
        table = ChainingHashTable(table_size=4, hash_func=lambda key, size: 0, max_load_factor=100.0)
        for item in self.sample:
            table.insert(item)
        middle = self.sample[len(self.sample) // 2]
        self.assertTrue(table.remove(middle.id))
        self.assertIsNone(table.search(middle.id))
        for item in self.sample:
            if item.id != middle.id:
                self.assertEqual(table.search(item.id), item)

    def test_resize_keeps_all_records(self) -> None:
        for item in self.sample:
            self.table.insert(item)
        before = sorted(item.id for item in self.table.items())
        self.table.resize(self.table.table_size * 4)
        after = sorted(item.id for item in self.table.items())
        self.assertEqual(before, after)
        self.assertEqual(self.table.size, len(self.sample))
        self.assertEqual(self.table.table_size, 64)
        for item in self.sample:
            self.assertEqual(self.table.search(item.id), item)

    def test_auto_resize_on_load_factor(self) -> None:
        table = ChainingHashTable(table_size=4, hash_func="mix", max_load_factor=1.0)
        for item in self.sample:
            table.insert(item)
        self.assertGreater(table.table_size, 4)
        self.assertLessEqual(table.load_factor, 1.0)
        for item in self.sample:
            self.assertEqual(table.search(item.id), item)

    def test_statistics(self) -> None:
        for item in self.sample:
            self.table.insert(item)
        stats = self.table.statistics()
        self.assertEqual(stats["бакетов"], self.table.table_size)
        self.assertEqual(stats["записей"], len(self.sample))
        self.assertAlmostEqual(
            stats["средняя длина цепочки"],
            len(self.sample) / self.table.table_size,
            places=3,
        )
        self.assertGreaterEqual(stats["максимальная длина цепочки"], stats["средняя длина цепочки"])
        self.assertAlmostEqual(stats["коэффициент заполнения"], self.table.load_factor, places=3)

    def test_invalid_arguments(self) -> None:
        with self.assertRaises(ValueError):
            ChainingHashTable(table_size=0)
        with self.assertRaises(ValueError):
            ChainingHashTable(table_size=8, max_load_factor=0.0)


class TestOpenAddressingHashTable(unittest.TestCase):
    """Проверки открытой адресации для трёх стратегий пробирования."""

    def setUp(self) -> None:
        self.sample = make_sample_equipment()

    def build(self, strategy: str, size: int = 32) -> OpenAddressingHashTable:
        return OpenAddressingHashTable(
            table_size=size, probe=strategy, hash_func="mix", max_load_factor=1.0
        )

    def test_interface(self) -> None:
        self.assertIsInstance(self.build("linear"), HashTable)

    def test_insert_and_search(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    self.assertTrue(table.insert(item))
                self.assertEqual(table.size, len(self.sample))
                for item in self.sample:
                    found = table.search(item.id)
                    self.assertIsNotNone(found)
                    self.assertEqual(found, item)

    def test_search_missing_key(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    table.insert(item)
                self.assertIsNone(table.search(999_999))

    def test_duplicate_insert_updates_record(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                original = self.sample[0]
                table.insert(original)
                updated = Equipment(original.id, "Обновлённое имя", "Аудитория 400", STATUS_ISSUED)
                self.assertFalse(table.insert(updated))
                self.assertEqual(table.size, 1)
                self.assertEqual(table.search(original.id), updated)

    def test_remove_replaces_slot_with_tombstone(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    table.insert(item)
                target = self.sample[2]
                self.assertTrue(table.remove(target.id))
                self.assertIsNone(table.search(target.id))
                self.assertEqual(table.tombstones, 1)
                self.assertEqual(table.size, len(self.sample) - 1)
                self.assertIn("x", table.slots_view())  # «x» - метка удаления
                # белая проверка: в массиве таблицы действительно стоит TOMBSTONE
                self.assertIn(TOMBSTONE, table._slots)
                self.assertFalse(table.remove(target.id))

    def test_tombstone_does_not_break_probe_chain(self) -> None:
        # удаление в середине кластера не должно «разорвать» цепочку пробирования
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = OpenAddressingHashTable(
                    table_size=64, probe=strategy, hash_func="simple", max_load_factor=1.0
                )
                keys = [1, 65, 129, 193, 257]  # все дают один хеш-адрес при m = 64
                for key in keys:
                    table.insert(Equipment(key, f"Объект {key}", "Аудитория 1"))
                self.assertEqual(table.search(257), table.search(257))
                self.assertTrue(table.remove(65))
                self.assertIsNone(table.search(65))
                # записи, стоявшие дальше по последовательности пробирования, находятся
                self.assertIsNotNone(table.search(129))
                self.assertIsNotNone(table.search(193))
                self.assertIsNotNone(table.search(257))

    def test_resize_keeps_records_and_drops_tombstones(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    table.insert(item)
                table.remove(self.sample[0].id)
                table.remove(self.sample[5].id)
                self.assertEqual(table.tombstones, 2)
                expected = sorted(item.id for item in self.sample
                                  if item.id not in (self.sample[0].id, self.sample[5].id))
                table.resize(table.table_size * 2)
                self.assertEqual(table.tombstones, 0)
                self.assertEqual(sorted(item.id for item in table.items()), expected)
                for item in self.sample:
                    if item.id in expected:
                        self.assertIsNotNone(table.search(item.id))

    def test_auto_resize_keeps_records(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = OpenAddressingHashTable(
                    table_size=8, probe=strategy, hash_func="mix", max_load_factor=0.75
                )
                for item in self.sample:
                    table.insert(item)
                self.assertGreater(table.table_size, 8)
                self.assertLessEqual(table.load_factor, 0.75)
                for item in self.sample:
                    self.assertEqual(table.search(item.id), item)

    def test_statistics(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    table.insert(item)
                stats = table.statistics()
                self.assertEqual(stats["позиций"], table.table_size)
                self.assertEqual(stats["записей"], len(self.sample))
                self.assertEqual(stats["меток удаления"], 0)
                self.assertAlmostEqual(stats["коэффициент заполнения"], table.load_factor, places=3)
                self.assertGreaterEqual(stats["всего проб"], len(self.sample))

    def test_items_returns_all_records(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                table = self.build(strategy)
                for item in self.sample:
                    table.insert(item)
                self.assertEqual(
                    sorted(item.id for item in table.items()),
                    sorted(item.id for item in self.sample),
                )

    def test_invalid_probe_strategy(self) -> None:
        with self.assertRaises(ValueError):
            OpenAddressingHashTable(table_size=8, probe="random")

    def test_invalid_table_size(self) -> None:
        with self.assertRaises(ValueError):
            OpenAddressingHashTable(table_size=-1)


class TestRandomOperations(unittest.TestCase):
    """Случайные операции сверяются с эталонным словарём."""

    def _check(self, table: HashTable, model: dict[int, Equipment]) -> None:
        self.assertEqual(table.size, len(model))
        self.assertEqual(sorted(item.id for item in table.items()), sorted(model))
        for key, item in model.items():
            self.assertEqual(table.search(key), item)

    def test_chaining_random_operations(self) -> None:
        random.seed(42)
        table = ChainingHashTable(table_size=8, hash_func="mix", max_load_factor=1.0)
        model: dict[int, Equipment] = {}
        for step in range(400):
            key = random.randint(1, 120)
            if key not in model and random.random() < 0.6:
                item = Equipment(key, f"Объект {key}", f"Аудитория {step % 10}", STATUS_OK)
                table.insert(item)
                model[key] = item
            else:
                removed = table.remove(key)
                self.assertEqual(removed, key in model)
                model.pop(key, None)
            if step % 50 == 0:
                self._check(table, model)
        self._check(table, model)

    def test_open_addressing_random_operations(self) -> None:
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                random.seed(7)
                table = OpenAddressingHashTable(
                    table_size=16, probe=strategy, hash_func="mix", max_load_factor=0.75
                )
                model: dict[int, Equipment] = {}
                for step in range(400):
                    key = random.randint(1, 60)
                    if key not in model and random.random() < 0.6:
                        item = Equipment(key, f"Объект {key}", f"Аудитория {step % 10}", STATUS_OK)
                        table.insert(item)
                        model[key] = item
                    else:
                        removed = table.remove(key)
                        self.assertEqual(removed, key in model)
                        model.pop(key, None)
                    if step % 50 == 0:
                        self._check(table, model)
                self._check(table, model)


if __name__ == "__main__":
    unittest.main()
