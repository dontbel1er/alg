"""Автотесты задания «Диспетчер заявок службы поддержки».

Запуск:  python -m unittest -v test_dispatcher
"""

from __future__ import annotations

import random
import unittest

from bst import (
    BinarySearchTree,
    TreeNode,
    count_leaves,
    count_nodes,
    delete,
    find_max,
    find_min,
    get_depth,
    height,
    insert,
    search,
    validate_bst,
)
from heap import build_max_heap, heap_sort_in_place, is_max_heap, request_key
from heap import BinaryMaxHeap, heap_sort, heap_sort_desc
from model import Request, make_sample_tickets


class TestBST(unittest.TestCase):
    def setUp(self) -> None:
        self.requests = make_sample_tickets()
        self.tree = BinarySearchTree(self.requests)

    def test_size_and_contains(self) -> None:
        self.assertEqual(self.tree.size, len(self.requests))
        for request in self.requests:
            self.assertIn(request.id, self.tree)

    def test_insert_rejects_duplicates(self) -> None:
        # 50 - идентификатор корня из исходного набора, он уже есть
        self.assertFalse(self.tree.insert(Request(50, "Дубль", 1)))
        self.assertEqual(self.tree.size, len(self.requests))

    def test_search(self) -> None:
        self.assertIsNotNone(self.tree.search(50))
        self.assertIsNotNone(self.tree.search(90))
        self.assertIsNone(self.tree.search(100500))

    def test_inorder_is_sorted(self) -> None:
        keys = [t.id for t in self.tree.inorder()]
        self.assertEqual(keys, sorted(keys))

    def test_traversals_visit_all_nodes_once(self) -> None:
        n = len(self.requests)
        self.assertEqual(len(self.tree.preorder()), n)
        self.assertEqual(len(self.tree.inorder()), n)
        self.assertEqual(len(self.tree.postorder()), n)
        self.assertEqual(len(self.tree.level_order()), n)
        self.assertEqual(
            sorted(t.id for t in self.tree.preorder()),
            sorted(t.id for t in self.tree.postorder()),
        )
        self.assertEqual(
            sorted(t.id for t in self.tree.level_order()),
            sorted(t.id for t in self.tree.inorder()),
        )

    def test_preorder_root_first(self) -> None:
        self.assertEqual(self.tree.preorder()[0].id, self.tree.root.request.id)
        self.assertEqual(self.tree.postorder()[-1].id, self.tree.root.request.id)

    def test_remove_leaf(self) -> None:
        # 10 - лист исходного дерева (все ID меньше 10 отсутствуют)
        self.assertTrue(self.tree.remove(10))
        self.assertIsNone(self.tree.search(10))
        self.assertEqual(self.tree.size, len(self.requests) - 1)

    def test_remove_missing(self) -> None:
        self.assertFalse(self.tree.remove(777))
        self.assertEqual(self.tree.size, len(self.requests))

    def test_remove_node_with_one_child(self) -> None:
        # строим дерево с одним потомком вручную
        tree = BinarySearchTree()
        tree.insert(Request(10, "корень", 1))
        tree.insert(Request(20, "правый лист", 1))
        tree.insert(Request(5, "левый лист", 1))
        self.assertTrue(tree.remove(20))
        self.assertIsNone(tree.search(20))
        self.assertIsNotNone(tree.search(10))
        self.assertTrue(tree.is_bst())

    def test_remove_node_with_two_children(self) -> None:
        tree = BinarySearchTree()
        for request_id in (50, 30, 70, 20, 40, 60, 80):
            tree.insert(Request(request_id, f"заявка {request_id}", 1))
        self.assertTrue(tree.remove(50))          # два потомка
        self.assertIsNone(tree.search(50))
        self.assertIsNotNone(tree.search(60))      # преемник занял место корня
        self.assertEqual(tree.root.request.id, 60)
        self.assertTrue(tree.is_bst())
        self.assertEqual([t.id for t in tree.inorder()], [20, 30, 40, 60, 70, 80])

    def test_properties_hold_after_random_deletions(self) -> None:
        random.seed(2026)
        ids = [t.id for t in self.requests]
        for _ in range(len(ids)):
            victim = random.choice(ids)
            self.tree.remove(victim)
            ids.remove(victim)
            ok, problems = self.tree.check_bst_properties()
            self.assertTrue(ok, problems)
        self.assertEqual(self.tree.size, len(ids))

    def test_check_bst_properties_detects_broken_tree(self) -> None:
        tree = BinarySearchTree([Request(10, "a", 1), Request(5, "b", 1)])
        tree.root.right = TreeNode(Request(3, "c", 1))  # 3 должно быть в левом поддереве
        ok, problems = tree.check_bst_properties()
        self.assertFalse(ok)
        self.assertTrue(problems)

    def test_characteristics(self) -> None:
        stats = self.tree.characteristics()
        self.assertEqual(stats["size"], len(self.requests))
        self.assertEqual(stats["leaves"] + stats["internal_nodes"], stats["size"])
        self.assertEqual(stats["min_key"], min(t.id for t in self.requests))
        self.assertEqual(stats["max_key"], max(t.id for t in self.requests))
        self.assertEqual(stats["height"], self.tree.height)
        self.assertEqual(len(stats["nodes_by_level"]), self.tree.height)

    def test_level_order_groups_by_depth(self) -> None:
        levels = self.tree.levels()
        self.assertEqual(len(levels), self.tree.height)
        self.assertEqual(sum(len(level) for level in levels), self.tree.size)


class TestHeap(unittest.TestCase):
    def test_build_max_heap(self) -> None:
        heap = BinaryMaxHeap(items=[1, 3, 2, 7, 5])
        self.assertTrue(heap.is_max_heap())
        self.assertEqual(heap.peek(), 7)

    def test_push_and_pop(self) -> None:
        heap = BinaryMaxHeap(items=[1, 3, 2])
        heap.push(10)
        heap.push(0)
        self.assertTrue(heap.is_max_heap())
        self.assertEqual(heap.pop(), 10)
        self.assertEqual(heap.pop(), 3)
        self.assertEqual(heap.pop(), 2)

    def test_pop_empty_raises(self) -> None:
        with self.assertRaises(IndexError):
            BinaryMaxHeap().pop()

    def test_heap_sort_ascending(self) -> None:
        data = [5, 1, 9, 3, 7, 2]
        self.assertEqual(heap_sort(data), [1, 2, 3, 5, 7, 9])
        self.assertEqual(heap_sort_desc(data), [9, 7, 5, 3, 2, 1])

    def test_heap_sort_matches_sorted(self) -> None:
        random.seed(2026)
        for _ in range(50):
            data = [random.randint(-100, 100) for _ in range(random.randint(0, 60))]
            self.assertEqual(heap_sort(data), sorted(data))

    def test_heap_sort_by_priority(self) -> None:
        requests = make_sample_tickets()
        result = heap_sort(requests, key=lambda t: t.priority)
        priorities = [t.priority for t in result]
        self.assertEqual(priorities, sorted(priorities))
        self.assertEqual(result[-1].priority, max(t.priority for t in requests))

    def test_levels(self) -> None:
        heap = BinaryMaxHeap(items=[1, 2, 3, 4, 5, 6, 7])
        levels = heap.levels()
        self.assertEqual([len(level) for level in levels], [1, 2, 4])
        self.assertEqual(sum(len(level) for level in levels), 7)

    def test_sift_down_repairs_property(self) -> None:
        heap = BinaryMaxHeap(items=[])
        heap._items = [1, 9, 8, 7, 6]
        heap.sift_down(0)
        self.assertTrue(heap.is_max_heap())


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestTaskRequirements(unittest.TestCase):
    """Проверки по контрольным результатам технического задания.

    Исходные данные: 15 заявок из задания, добавляемых в дерево
    строго в указанном порядке.
    """

    def setUp(self) -> None:
        self.requests = make_sample_tickets()
        self.root: TreeNode | None = None
        for request in self.requests:
            self.root = insert(self.root, request)

    # ---------- этап 1 ----------

    def test_task_requests_match_task(self) -> None:
        """Исходный набор совпадает с заданием (15 заявок)."""
        self.assertEqual(len(self.requests), 15)
        self.assertEqual(self.requests[0].id, 50)
        self.assertEqual(self.requests[0].priority, 9)
        self.assertEqual(self.requests[-1].id, 90)
        self.assertEqual(self.requests[-1].priority, 6)

    def test_insert_rejects_duplicate(self) -> None:
        """Функция insert отклоняет повторяющийся идентификатор."""
        with self.assertRaises(ValueError):
            insert(self.root, Request(50, "Дубль", 1))

    # ---------- этап 2: обходы ----------

    def test_preorder_matches_task(self) -> None:
        """Прямой обход совпадает с контрольным результатом."""
        tree = BinarySearchTree(self.requests)
        self.assertEqual(
            [r.id for r in tree.preorder()],
            [50, 30, 20, 10, 25, 40, 35, 45, 70, 60, 55, 65, 80, 75, 90],
        )

    def test_inorder_matches_task(self) -> None:
        """Симметричный обход совпадает с контрольным результатом."""
        tree = BinarySearchTree(self.requests)
        self.assertEqual(
            [r.id for r in tree.inorder()],
            [10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90],
        )

    def test_postorder_matches_task(self) -> None:
        """Обратный обход совпадает с контрольным результатом."""
        tree = BinarySearchTree(self.requests)
        self.assertEqual(
            [r.id for r in tree.postorder()],
            [10, 25, 20, 35, 45, 40, 30, 55, 65, 60, 75, 90, 80, 70, 50],
        )

    def test_level_order_matches_task(self) -> None:
        """Уровневый обход совпадает с контрольным результатом."""
        tree = BinarySearchTree(self.requests)
        self.assertEqual(
            [r.id for r in tree.level_order()],
            [50, 30, 70, 20, 40, 60, 80, 10, 25, 35, 45, 55, 65, 75, 90],
        )

    # ---------- этап 3: поиск и анализ ----------

    def test_search_returns_path(self) -> None:
        """Поиск возвращает заявку и путь просмотренных идентификаторов."""
        found, path = search(self.root, 65)
        self.assertIsNotNone(found)
        self.assertEqual(found.id, 65)
        self.assertEqual(path, [50, 70, 60, 65])

    def test_search_missing_request(self) -> None:
        """Отсутствующая заявка не найдена, путь просмотренных узлов не пуст."""
        found, path = search(self.root, 99)
        self.assertIsNone(found)
        self.assertTrue(path)

    def test_characteristics_match_task(self) -> None:
        """Характеристики совпадают с контрольными значениями задания."""
        self.assertEqual(count_nodes(self.root), 15)
        self.assertEqual(count_leaves(self.root), 8)
        self.assertEqual(height(self.root), 4)
        self.assertEqual(find_min(self.root).id, 10)
        self.assertEqual(find_max(self.root).id, 90)
        self.assertEqual(get_depth(self.root, 65), 3)

    def test_validate_bst(self) -> None:
        """Исходное дерево удовлетворяет свойствам БДП."""
        self.assertTrue(validate_bst(self.root))

    def test_validate_bst_detects_broken_tree(self) -> None:
        """validate_bst проверяет всё дерево, а не только прямых потомков."""
        root = insert(None, Request(50, "a", 1))
        root.left = TreeNode(Request(10, "b", 1))
        root.right = TreeNode(Request(70, "c", 1))
        # значение 60 в левом поддереве нарушает границы БДП
        root.left.right = TreeNode(Request(60, "d", 1))
        self.assertFalse(validate_bst(root))

    # ---------- этап 4: изменение дерева ----------

    def test_stage_4_sequence(self) -> None:
        """Сценарий этапа 4 приводит к контрольному состоянию дерева."""
        root = insert(self.root, Request(37, "Утечка данных", 16))
        with self.assertRaises(ValueError):
            insert(root, Request(50, "Дубль", 1))
        root = delete(root, 10)
        root = delete(root, 35)
        root = delete(root, 70)
        before = count_nodes(root)
        root = delete(root, 999)
        self.assertEqual(count_nodes(root), before)
        self.assertEqual(count_nodes(root), 13)
        self.assertEqual(height(root), 4)
        self.assertTrue(validate_bst(root))

        remaining: list[int] = []

        def walk(node: TreeNode | None) -> None:
            if node is None:
                return
            walk(node.left)
            remaining.append(node.request.id)
            walk(node.right)

        walk(root)
        self.assertEqual(
            remaining,
            [20, 25, 30, 37, 40, 45, 50, 55, 60, 65, 75, 80, 90],
        )

    def test_delete_leaf_single_and_two_children(self) -> None:
        """Удаляются лист, узел с одним потомком и узел с двумя потомками."""
        root = insert(None, Request(50, "a", 1))
        root = insert(root, Request(30, "b", 1))
        root = insert(root, Request(70, "c", 1))
        root = insert(root, Request(20, "d", 1))
        root = insert(root, Request(40, "e", 1))
        root = delete(root, 20)          # лист
        self.assertIsNone(search(root, 20)[0])
        root = delete(root, 30)          # один потомок
        self.assertIsNone(search(root, 30)[0])
        root = delete(root, 70)          # два потомка
        self.assertIsNone(search(root, 70)[0])
        self.assertTrue(validate_bst(root))

    def test_delete_missing_node_keeps_tree(self) -> None:
        """Удаление отсутствующего узла не меняет дерево."""
        before = count_nodes(self.root)
        self.root = delete(self.root, 999)
        self.assertEqual(count_nodes(self.root), before)

    # ---------- этап 5: куча ----------

    def test_build_max_heap_matches_task(self) -> None:
        """Массив кучи после построения совпадает с контрольным из задания."""
        root = insert(self.root, Request(37, "Утечка данных", 16))
        root = delete(root, 10)
        root = delete(root, 35)
        root = delete(root, 70)

        data: list[Request] = []

        def collect(node: TreeNode | None) -> None:
            if node is None:
                return
            collect(node.left)
            data.append(node.request)
            collect(node.right)

        collect(root)
        build_max_heap(data)
        self.assertEqual(
            [f"{r.id}({r.priority})" for r in data],
            [
                "37(16)", "75(14)", "80(15)", "60(11)", "65(12)", "45(8)",
                "50(9)", "55(10)", "25(3)", "20(2)", "40(7)", "30(4)", "90(6)",
            ],
        )
        self.assertTrue(is_max_heap(data))

    # ---------- этап 6: сортировка ----------

    def test_heap_sort_in_place(self) -> None:
        """Сортировка кучей идёт на месте и даёт неубывающий порядок ключей."""
        data = list(self.requests)
        before = list(data)
        result = heap_sort_in_place(data)
        self.assertIs(result, data)
        self.assertEqual(len(data), len(before))
        keys = [request_key(r) for r in data]
        self.assertEqual(keys, sorted(keys))

    def test_heap_sort_key_is_priority_then_id(self) -> None:
        """Ключ сравнения - (приоритет, идентификатор)."""
        low = Request(1, "a", 5)
        high = Request(2, "b", 5)
        self.assertLess(request_key(low), request_key(high))
        self.assertLess(request_key(Request(3, "c", 4)), request_key(low))
