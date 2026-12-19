"""Бинарное дерево поиска (БДП) для хранения заявок службы поддержки.

Ключ дерева - идентификатор заявки (id). Реализованы:
    * создание дерева и вставка узлов;
    * поиск узла по идентификатору;
    * удаление узла (три случая: лист, один потомок, два потомка);
    * обходы: прямой (preorder), симметричный (inorder), обратный (postorder),
      уровневый (level order);
    * характеристики дерева: высота, размер, число листьев, средняя глубина и др.;
    * проверка свойств бинарного дерева поиска.
"""

from __future__ import annotations

from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from model import Request


class TreeNode:
    """Узел бинарного дерева поиска."""

    __slots__ = ("request", "left", "right")

    def __init__(self, request: Request):
        self.request = request
        self.left: Optional["TreeNode"] = None
        self.right: Optional["TreeNode"] = None

    @property
    def key(self) -> int:
        """Ключ узла - идентификатор заявки."""
        return self.request.id

    def __repr__(self) -> str:
        return f"TreeNode({self.request!r})"


class BinarySearchTree:
    """Бинарное дерево поиска по идентификатору заявки."""

    def __init__(self, requests: Sequence[Request] | None = None):
        self.root: Optional[TreeNode] = None
        self._size = 0
        for request in requests or []:
            self.insert(request)

    # ------------------------------------------------------------- служебное
    def __len__(self) -> int:
        return self._size

    def __contains__(self, request_id: int) -> bool:
        return self.search(request_id) is not None

    @property
    def size(self) -> int:
        """Количество узлов дерева."""
        return self._size

    @property
    def height(self) -> int:
        """Высота дерева (число уровней; для пустого дерева - 0)."""
        return self._height(self.root)

    @staticmethod
    def _height(node: Optional[TreeNode]) -> int:
        if node is None:
            return 0
        return 1 + max(BinarySearchTree._height(node.left), BinarySearchTree._height(node.right))

    # -------------------------------------------------------------- вставка
    def insert(self, request: Request) -> bool:
        """Вставить заявку в дерево.

        Returns:
            True - заявка вставлена, False - идентификатор уже существует.
        Сложность: O(h), где h - высота дерева (в среднем O(log n)).
        """
        if self.root is None:
            self.root = TreeNode(request)
            self._size = 1
            return True

        current = self.root
        while True:
            if request.id == current.key:
                return False  # дубликаты запрещены (свойство БДП)
            if request.id < current.key:
                if current.left is None:
                    current.left = TreeNode(request)
                    self._size += 1
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = TreeNode(request)
                    self._size += 1
                    return True
                current = current.right

    # ---------------------------------------------------------------- поиск
    def search(self, request_id: int) -> Optional[Request]:
        """Найти заявку по идентификатору. Сложность: O(h)."""
        node = self.root
        while node is not None:
            if request_id == node.key:
                return node.request
            node = node.left if request_id < node.key else node.right
        return None

    def find_node(self, request_id: int) -> Optional[TreeNode]:
        """Найти узел по идентификатору (для служебных задач)."""
        node = self.root
        while node is not None:
            if request_id == node.key:
                return node
            node = node.left if request_id < node.key else node.right
        return None

    def min_ticket(self) -> Optional[Request]:
        """Заявка с минимальным идентификатором."""
        node = self.root
        if node is None:
            return None
        while node.left is not None:
            node = node.left
        return node.request

    def max_ticket(self) -> Optional[Request]:
        """Заявка с максимальным идентификатором."""
        node = self.root
        if node is None:
            return None
        while node.right is not None:
            node = node.right
        return node.request

    # -------------------------------------------------------------- удаление
    def remove(self, request_id: int) -> bool:
        """Удалить заявку по идентификатору.

        Returns:
            True - узел найден и удалён, False - узла нет.
        Сложность: O(h).
        """
        if self.root is None:
            return False
        parent, node = self._find_with_parent(request_id)
        if node is None:
            return False

        # Случай 1: у узла нет потомков - просто удаляем узел.
        if node.left is None and node.right is None:
            self._detach(parent, node)
        # Случай 2: у узла ровно один потомок - заменяем узел потомком.
        elif node.left is None or node.right is None:
            child = node.left if node.left is not None else node.right
            self._replace(parent, node, child)
        # Случай 3: у узла два потомка - заменяем содержимое узла
        # минимальным элементом правого поддерева и удаляем тот элемент.
        else:
            successor_parent: Optional[TreeNode] = node
            successor = node.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left
            node.request = successor.request
            if successor_parent is node:
                successor_parent.right = successor.right
            else:
                successor_parent.left = successor.right
        self._size -= 1
        return True

    def _find_with_parent(self, request_id: int) -> Tuple[Optional[TreeNode], Optional[TreeNode]]:
        """Найти узел и его родителя."""
        parent: Optional[TreeNode] = None
        node = self.root
        while node is not None:
            if request_id == node.key:
                return parent, node
            parent = node
            node = node.left if request_id < node.key else node.right
        return parent, None

    def _detach(self, parent: Optional[TreeNode], node: TreeNode) -> None:
        """Отсоединить лист от дерева."""
        if parent is None:
            self.root = None
        elif parent.left is node:
            parent.left = None
        else:
            parent.right = None

    def _replace(self, parent: Optional[TreeNode], node: TreeNode, child: TreeNode) -> None:
        """Заменить узел его единственным потомком."""
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child

    # -------------------------------------------------------------- обходы
    def preorder(self) -> List[Request]:
        """Прямой обход (корень, левое, правое). Сложность: O(n)."""
        result: List[Request] = []

        def walk(node: Optional[TreeNode]) -> None:
            if node is None:
                return
            result.append(node.request)
            walk(node.left)
            walk(node.right)

        walk(self.root)
        return result

    def inorder(self) -> List[Request]:
        """Симметричный обход (левое, корень, правое).

        Для бинарного дерева поиска даёт ключи в возрастающем порядке.
        Сложность: O(n).
        """
        result: List[Request] = []
        stack: List[TreeNode] = []
        node = self.root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            result.append(node.request)
            node = node.right
        return result

    def postorder(self) -> List[Request]:
        """Обратный обход (левое, правое, корень). Сложность: O(n)."""
        result: List[Request] = []

        def walk(node: Optional[TreeNode]) -> None:
            if node is None:
                return
            walk(node.left)
            walk(node.right)
            result.append(node.request)

        walk(self.root)
        return result

    def level_order(self) -> List[Request]:
        """Уровневый обход (обход в ширину). Сложность: O(n)."""
        result: List[Request] = []
        if self.root is None:
            return result
        queue: List[TreeNode] = [self.root]
        head = 0
        while head < len(queue):
            node = queue[head]
            head += 1
            result.append(node.request)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        return result

    def levels(self) -> List[List[Request]]:
        """Представить дерево по уровням (уровень 0 - корень)."""
        levels: List[List[Request]] = []
        current: List[TreeNode] = [self.root] if self.root is not None else []
        while current:
            levels.append([node.request for node in current])
            nxt: List[TreeNode] = []
            for node in current:
                if node.left is not None:
                    nxt.append(node.left)
                if node.right is not None:
                    nxt.append(node.right)
            current = nxt
        return levels

    # -------------------------------------------------------- характеристики
    def characteristics(self) -> Dict[str, object]:
        """Вычислить характеристики дерева.

        Возвращает словарь со значениями:
            size, height, leaves, internal_nodes, min_key, max_key, sum_keys,
            avg_key, average_depth, max_depth, width, is_balanced,
            is_complete, is_full, nodes_by_level.
        """
        if self.root is None:
            return {
                "size": 0, "height": 0, "leaves": 0, "internal_nodes": 0,
                "min_key": None, "max_key": None, "sum_keys": 0, "avg_key": 0.0,
                "average_depth": 0.0, "max_depth": 0, "width": 0,
                "is_balanced": True, "is_complete": True, "is_full": True,
                "nodes_by_level": [],
            }

        leaves = 0
        internal = 0
        sum_keys = 0
        depth_sum = 0
        max_depth = 0
        nodes_by_level: Dict[int, int] = {}

        def walk(node: TreeNode, depth: int) -> None:
            nonlocal leaves, internal, sum_keys, depth_sum, max_depth
            sum_keys += node.key
            depth_sum += depth
            max_depth = max(max_depth, depth)
            nodes_by_level[depth] = nodes_by_level.get(depth, 0) + 1
            if node.left is None and node.right is None:
                leaves += 1
            else:
                internal += 1
            if node.left is not None:
                walk(node.left, depth + 1)
            if node.right is not None:
                walk(node.right, depth + 1)

        walk(self.root, 0)
        size = self._size
        return {
            "size": size,
            "height": max_depth + 1,
            "leaves": leaves,
            "internal_nodes": internal,
            "min_key": self.min_ticket().id,  # type: ignore[union-attr]
            "max_key": self.max_ticket().id,  # type: ignore[union-attr]
            "sum_keys": sum_keys,
            "avg_key": round(sum_keys / size, 2),
            "average_depth": round(depth_sum / size, 2),
            "max_depth": max_depth,
            "width": max(nodes_by_level.values()),
            "is_balanced": self.is_balanced(),
            "is_complete": self.is_complete(),
            "is_full": self.is_full(),
            "nodes_by_level": [nodes_by_level.get(d, 0) for d in range(max_depth + 1)],
        }

    def balance_factors(self) -> Dict[int, int]:
        """Баланс-фактор каждого узла: height(left) - height(right)."""
        factors: Dict[int, int] = {}

        def walk(node: TreeNode) -> None:
            factors[node.key] = self._height(node.left) - self._height(node.right)
            if node.left is not None:
                walk(node.left)
            if node.right is not None:
                walk(node.right)

        if self.root is not None:
            walk(self.root)
        return factors

    def is_balanced(self) -> bool:
        """Проверить сбалансированность: |balance factor| <= 1 в каждом узле."""
        for factor in self.balance_factors().values():
            if abs(factor) > 1:
                return False
        return True

    def is_complete(self) -> bool:
        """Проверить полноту: все уровни заполнены, кроме, возможно, последнего,
        который заполнен слева направо."""
        if self.root is None:
            return True
        queue: List[Optional[TreeNode]] = [self.root]
        head = 0
        seen_none = False
        while head < len(queue):
            node = queue[head]
            head += 1
            if node is None:
                seen_none = True
            else:
                if seen_none:
                    return False
                queue.append(node.left)
                queue.append(node.right)
        return True

    def is_full(self) -> bool:
        """Проверить, что у каждого узла либо 0, либо 2 потомка."""
        if self.root is None:
            return True
        stack = [self.root]
        while stack:
            node = stack.pop()
            if (node.left is None) != (node.right is None):
                return False
            if node.left is not None:
                stack.append(node.left)
                if node.right is not None:
                    stack.append(node.right)
        return True

    # ------------------------------------------- проверка свойств БДП
    def check_bst_properties(self) -> Tuple[bool, List[str]]:
        """Проверить свойства бинарного дерева поиска.

        Проверяются:
            1) симметричный обход строго возрастает (нет дубликатов, порядок соблюдён);
            2) для каждого узла все ключи левого поддерева меньше ключа узла,
               все ключи правого поддерева - больше (проверка границ);
            3) отсутствуют циклы и «висячие» ссылки (структура корректна).

        Returns:
            (True, []) - все свойства выполнены; иначе (False, список причин).
        """
        problems: List[str] = []

        keys = [t.id for t in self.inorder()]
        for i in range(1, len(keys)):
            if keys[i] == keys[i - 1]:
                problems.append(f"дубликат ключа {keys[i]}")
            elif keys[i] < keys[i - 1]:
                problems.append(
                    f"нарушен порядок ключей: {keys[i - 1]} > {keys[i]} в симметричном обходе"
                )
                break

        def check_bounds(node: Optional[TreeNode], low: Optional[int], high: Optional[int]) -> None:
            if node is None:
                return
            if low is not None and node.key <= low:
                problems.append(
                    f"узел {node.key} в левом поддереве не меньше границы {low}"
                )
            if high is not None and node.key >= high:
                problems.append(
                    f"узел {node.key} в правом поддереве не больше границы {high}"
                )
            check_bounds(node.left, low, node.key)
            check_bounds(node.right, node.key, high)

        check_bounds(self.root, None, None)
        return (not problems), problems

    def is_bst(self) -> bool:
        """Краткая проверка свойств БДП."""
        ok, _ = self.check_bst_properties()
        return ok

    # ---------------------------------------------------------------- вывод
    def print_tree(self) -> None:
        """Печать дерева в консоль (уровнями, с указанием направления)."""
        if self.root is None:
            print("  (дерево пустое)")
            return
        levels = self.levels()
        for index, level in enumerate(levels):
            ids = "  ".join(f"{t.id:>3}" for t in level)
            print(f"  уровень {index}: {ids}")
        print(f"  уровни: 0 = корень; ветви: левая - влево, правая - вправо")

    def as_dict(self) -> Optional[dict]:
        """Представить дерево как вложенный словарь (для вывода/сериализации)."""
        if self.root is None:
            return None
        return {
            "id": self.root.request.id,
            "title": self.root.request.title,
            "priority": self.root.request.priority,
            "left": self.as_dict_from(self.root.left),
            "right": self.as_dict_from(self.root.right),
        }

    @staticmethod
    def as_dict_from(node: Optional[TreeNode]) -> Optional[dict]:
        if node is None:
            return None
        return {
            "id": node.request.id,
            "title": node.request.title,
            "priority": node.request.priority,
            "left": BinarySearchTree.as_dict_from(node.left),
            "right": BinarySearchTree.as_dict_from(node.right),
        }


def insert(root: "TreeNode | None", request: Request) -> "TreeNode | None":
    """Вставить заявку в бинарное дерево поиска - функция из задания.

    Заявки с меньшим id размещаются слева, с большим - справа;
    повторяющиеся идентификаторы не добавляются.

    Возвращает корень дерева: если корень уже существовал, это тот же
    объект, если дерево было пустым - новая вершина.
    """
    if root is None:
        return TreeNode(request)
    if request.id < root.request.id:
        root.left = insert(root.left, request)
    elif request.id > root.request.id:
        root.right = insert(root.right, request)
    else:
        # повторяющийся идентификатор не добавляется
        raise ValueError(f"Заявка с id={request.id} уже есть в дереве")
    return root


# ----------------------------------------------------------------------
# Функции этапов 3 и 4 технического задания
#
# Задание требует именно свободных функций с такими именами:
# search, find_min, find_max, count_nodes, count_leaves, height,
# get_depth, validate_bst, delete. Они работают с узлом TreeNode.
# ----------------------------------------------------------------------


def search(
    root: "TreeNode | None", request_id: int
) -> tuple[Request | None, list[int]]:
    """Найти заявку по идентификатору.

    Возвращает пару (заявка, путь): сама заявка (None, если не найдена)
    и последовательность идентификаторов, просмотренных от корня до
    искомого узла включительно.
    """
    path: list[int] = []
    node = root
    while node is not None:
        path.append(node.request.id)
        if node.request.id == request_id:
            return node.request, path
        node = node.left if request_id < node.request.id else node.right
    return None, path


def find_min(root: "TreeNode | None") -> Request | None:
    """Заявка с наименьшим идентификатором."""
    if root is None:
        return None
    node = root
    while node.left is not None:
        node = node.left
    return node.request


def find_max(root: "TreeNode | None") -> Request | None:
    """Заявка с наибольшим идентификатором."""
    if root is None:
        return None
    node = root
    while node.right is not None:
        node = node.right
    return node.request


def count_nodes(root: "TreeNode | None") -> int:
    """Количество узлов дерева."""
    if root is None:
        return 0
    return 1 + count_nodes(root.left) + count_nodes(root.right)


def count_leaves(root: "TreeNode | None") -> int:
    """Количество листьев - узлов без потомков."""
    if root is None:
        return 0
    if root.left is None and root.right is None:
        return 1
    return count_leaves(root.left) + count_leaves(root.right)


def height(root: "TreeNode | None") -> int:
    """Высота дерева в уровнях.

    Высота пустого дерева равна 0, дерева из одного узла - 1.
    """
    if root is None:
        return 0
    return 1 + max(height(root.left), height(root.right))


def get_depth(root: "TreeNode | None", request_id: int) -> int:
    """Глубина узла с заявкой request_id.

    Глубина - число рёбер от корня до узла, поэтому у корня она 0.
    Если заявка не найдена - 0.
    """
    if root is None:
        return 0
    if root.request.id == request_id:
        return 0
    if request_id < root.request.id:
        return 1 + get_depth(root.left, request_id)
    return 1 + get_depth(root.right, request_id)


def validate_bst(root: "TreeNode | None") -> bool:
    """Проверить, что дерево является бинарным деревом поиска.

    Проверяется всё дерево, а не только непосредственные потомки
    каждого узла: для каждого поддерева задаются границы ключей, и
    все ключи в поддереве должны лежать между ними.
    """
    if root is None:
        return True

    def check(node: "TreeNode | None", low: int | None, high: int | None) -> bool:
        if node is None:
            return True
        value = node.request.id
        if low is not None and value <= low:
            return False
        if high is not None and value >= high:
            return False
        return check(node.left, low, value) and check(node.right, value, high)

    return check(root, None, None)


def delete(root: "TreeNode | None", request_id: int) -> "TreeNode | None":
    """Удалить узел с заявкой request_id и вернуть новый корень дерева.

    Обрабатываются все случаи: удаление листа, узла с одним потомком,
    узла с двумя потомками и корня; также удаление отсутствующего
    узла (дерево не меняется).

    При удалении узла с двумя потомками на его место переносится
    симметричный преемник (наименьший узел правого поддерева) вместе
    с заявкой целиком - переносится вся заявка, а не только её id.
    """
    if root is None:
        return None
    if request_id < root.request.id:
        root.left = delete(root.left, request_id)
        return root
    if request_id > root.request.id:
        root.right = delete(root.right, request_id)
        return root

    # нашли удаляемый узел
    if root.left is None:
        return root.right
    if root.right is None:
        return root.left

    # два потомка: заменяем симметричным преемником
    successor_parent = root.right
    successor = root.right
    while successor.left is not None:
        successor_parent = successor
        successor = successor.left
    # вся заявка целиком переносится на место удаляемой
    root.request = successor.request
    successor_parent.left = delete(successor_parent.left, successor.request.id)
    return root
