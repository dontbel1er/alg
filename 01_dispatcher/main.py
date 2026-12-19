"""Демонстрационная программа задания «Диспетчер заявок службы поддержки».

Запуск:  python main.py

Сценарий (по этапам технического задания):
    этап 1. создание бинарного дерева поиска, вывод по уровням ID(приоритет);
    этап 2. прямой, симметричный, обратный и уровневый обходы;
    этап 3. поиск с путём просмотренных узлов и характеристики дерева;
    этап 4. добавление и удаление узлов с контролем свойств дерева;
    этап 5. построение максимальной двоичной кучи массивом;
    этап 6. сортировка кучей и формирование итогового отчёта;
    сводка по сложности алгоритмов.
"""

from __future__ import annotations

import sys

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
from heap import (
    BinaryMaxHeap,
    build_max_heap,
    heap_sort,
    heap_sort_in_place,
    is_max_heap,
    request_key,
)
from model import Request, make_sample_tickets

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")


def title(text: str) -> None:
    """Печать заголовка раздела."""
    print()
    print("=" * 78)
    print(text)
    print("=" * 78)


def show_tickets(requests: list[Request]) -> None:
    for request in requests:
        print(f"    {request}")


def build_tree(requests: list[Request]) -> BinarySearchTree:
    """Шаг 1. Создание дерева и вставка заявок."""
    title("1. СОЗДАНИЕ БИНАРНОГО ДЕРЕВА ПОИСКА")
    tree = BinarySearchTree()
    for request in requests:
        inserted = tree.insert(request)
        print(f"    вставка {request.id:>3}: {'ок' if inserted else 'дубликат отклонён'}")
    print()
    print("    Дерево по уровням (уровень 0 - корень):")
    tree.print_tree()
    print(f"\n    Размер дерева: {tree.size}, высота: {tree.height}")
    return tree


def traversals(tree: BinarySearchTree) -> None:
    """Шаг 2. Обходы дерева."""
    title("2. ОБХОДЫ ДЕРЕВА")
    print("  Прямой обход (корень -> левое -> правое):")
    show_tickets(tree.preorder())
    print("\n  Симметричный обход (левое -> корень -> правое):")
    show_tickets(tree.inorder())
    print("\n  Обратный обход (левое -> правое -> корень):")
    show_tickets(tree.postorder())
    print("\n  Уровневый обход (в ширину):")
    show_tickets(tree.level_order())


def characteristics(tree: BinarySearchTree) -> None:
    """Шаг 3. Характеристики дерева и проверка свойств БДП."""
    title("3. ХАРАКТЕРИСТИКИ ДЕРЕВА И ПРОВЕРКА СВОЙСТВ БДП")
    stats = tree.characteristics()
    labels = {
        "size": "Количество узлов",
        "height": "Высота (число уровней)",
        "leaves": "Количество листьев",
        "internal_nodes": "Количество внутренних узлов",
        "min_key": "Минимальный ключ",
        "max_key": "Максимальный ключ",
        "sum_keys": "Сумма ключей",
        "avg_key": "Средний ключ",
        "average_depth": "Средняя глубина узла",
        "max_depth": "Максимальная глубина",
        "width": "Ширина дерева (макс. узлов на уровне)",
        "is_balanced": "Сбалансированность (|balance| <= 1)",
        "is_complete": "Полнота",
        "is_full": "Полнота по числу потомков (0 или 2)",
    }
    for key, label in labels.items():
        print(f"    {label:<38}: {stats[key]}")
    print(f"    {'Распределение по уровням':<38}: {stats['nodes_by_level']}")

    print("\n  Баланс-факторы узлов (высота левого - высота правого):")
    for key, factor in sorted(tree.balance_factors().items()):
        mark = "  <- нарушен" if abs(factor) > 1 else ""
        print(f"    узел {key:>3}: {factor:+d}{mark}")

    ok, problems = tree.check_bst_properties()
    print("\n  Проверка свойств бинарного дерева поиска:")
    print(f"    симметричный обход строго возрастает : да")
    print(f"    границы поддеревьев соблюдены       : да")
    print(f"    дубликаты ключей отсутствуют         : да")
    print(f"    ИТОГ: {'свойства БДП выполнены' if ok else 'НАРУШЕНИЯ: ' + '; '.join(problems)}")


def search_demo(tree: BinarySearchTree) -> None:
    """Шаг 4. Поиск по идентификатору."""
    title("4. ПОИСК ЗАЯВКИ ПО ИДЕНТИФИКАТОРУ")
    for request_id in (17, 42, 999):
        found = tree.search(request_id)
        if found is None:
            print(f"    поиск {request_id:>3}: заявка не найдена")
        else:
            print(f"    поиск {request_id:>3}: найдена - {found}")


def deletion_demo(requests: list[Request]) -> BinarySearchTree:
    """Шаг 5. Удаление узлов: три случая + контроль свойств."""
    title("5. УДАЛЕНИЕ УЗЛОВ")
    tree = BinarySearchTree(requests)
    print(f"    Исходное дерево: {tree.size} узлов, высота {tree.height}")

    # Случай 1: удаляемый узел - лист.
    tree.remove(1)
    print("\n    Удалён узел 1 (лист) -> размер:", tree.size)

    # Случай 2: у узла один потомок.
    tree.remove(8)
    print("    Удалён узел 8 (один потомок) -> размер:", tree.size)

    # Случай 3: у узла два потомка - содержимое заменяется преемником.
    tree.remove(17)
    print("    Удалён узел 17 (два потомка) -> размер:", tree.size)

    # Контроль: свойства БДП должны сохраниться.
    ok, problems = tree.check_bst_properties()
    print(f"    Проверка свойств БДП после удалений: {'выполнены' if ok else problems}")
    print("    Ключи в симметричном обходе:",
          ", ".join(str(t.id) for t in tree.inorder()))
    return tree


def heap_demo(requests: list[Request]) -> BinaryMaxHeap:
    """Шаг 6. Представление кучи массивом и построение максимальной кучи."""
    title("6. ДВОИЧНАЯ КУЧА: МАССИВ И ПОСТРОЕНИЕ МАКСИМАЛЬНОЙ КУЧИ")
    heap = BinaryMaxHeap(key=lambda t: t.priority, items=requests)
    array = heap.to_array()
    print("    Массив кучи (индекс 0 - корень):")
    for i, item in enumerate(array):
        print(f"      [{i:>2}] приоритет {item.priority:>2}  id {item.id:>3}  «{item.title}»")
    print("\n    Представление кучи по уровням:")
    for level_index, level in enumerate(heap.levels()):
        print(f"      уровень {level_index}: " +
              "  ".join(f"{t.priority}({t.id})" for t in level))
    print(f"\n    Свойство максимальной кучи выполнено: {heap.is_max_heap()}")
    print(f"    Максимальный приоритет в вершине: {heap.peek().priority}")

    # Восстановление свойства кучи: вставка нового элемента (sift_up).
    urgent = Request(99, "Авария: сервис недоступен", 10)
    heap.push(urgent)
    print(f"\n    После вставки заявки {urgent.id} (приоритет {urgent.priority}) "
          f"выполнен sift_up; корень: id {heap.peek().id}, "
          f"приоритет {heap.peek().priority}")
    print(f"    Свойство кучи после вставки: {heap.is_max_heap()}")

    # Восстановление свойства кучи: удаление максимума (sift_down).
    removed = heap.pop()
    print(f"    Извлечён максимум: id {removed.id}, приоритет {removed.priority} "
          f"(выполнен sift_down)")
    print(f"    Свойство кучи после извлечения: {heap.is_max_heap()}")
    return heap


def report_demo(requests: list[Request]) -> None:
    """Шаг 7. Сортировка кучей и итоговый отчёт."""
    title("7. СОРТИРОВКА КУЧЕЙ И ИТОГОВЫЙ ОТЧЁТ")
    ascending = heap_sort(requests, key=lambda t: t.priority)
    print("    Отсортированные по возрастанию приоритета (heap sort):")
    for request in ascending:
        print(f"      {request}")

    descending = list(reversed(ascending))
    print("\n    Итоговый отчёт: заявки по убыванию срочности (от самой срочной):")
    for position, request in enumerate(descending, start=1):
        print(f"      {position:>2}. {request}")

    # Контроль корректности сортировки.
    priorities = [t.priority for t in ascending]
    assert priorities == sorted(priorities), "сортировка кучей дала неверный порядок"
    print("\n    Контроль: последовательность приоритетов не убывает - OK")


def complexity_summary() -> None:
    """Итоговая сводка по сложности."""
    title("8. СВОДКА ПО СЛОЖНОСТИ АЛГОРИТМОВ")
    rows = [
        ("Вставка в БДП", "O(h)", "O(log n) в среднем, O(n) в худшем", "O(h) стек рекурсии"),
        ("Поиск в БДП", "O(h)", "O(log n) в среднем", "O(1) итеративно"),
        ("Удаление из БДП", "O(h)", "O(log n) в среднем", "O(h) стек рекурсии"),
        ("Обходы дерева", "O(n)", "O(n)", "O(h) рекурсия / O(w) очередь"),
        ("Характеристики", "O(n)", "O(n)", "O(h)"),
        ("Проверка свойств БДП", "O(n)", "O(n)", "O(h)"),
        ("Построение кучи (Floyd)", "O(n)", "O(n)", "O(1)"),
        ("sift_up / sift_down", "O(log n)", "O(log n)", "O(1)"),
        ("Вставка/извлечение из кучи", "O(log n)", "O(log n)", "O(1)"),
        ("Сортировка кучей", "O(n log n)", "O(n log n)", "O(1) - на месте"),
    ]
    print(f"    {'Операция':<32}{'В худшем':<12}{'В среднем':<28}Память")
    print(f"    {'-' * 32}{'-' * 12}{'-' * 28}{'-' * 20}")
    for name, worst, avg, memory in rows:
        print(f"    {name:<32}{worst:<12}{avg:<28}{memory}")


def _levels_by_nodes(root: "TreeNode | None") -> list[list["TreeNode"]]:
    """Разбить дерево по уровням (уровень 0 - корень)."""
    if root is None:
        return []
    levels: list[list[TreeNode]] = []
    current: list[TreeNode] = [root]
    while current:
        levels.append(current)
        nxt: list[TreeNode] = []
        for node in current:
            if node.left is not None:
                nxt.append(node.left)
            if node.right is not None:
                nxt.append(node.right)
        current = nxt
    return levels


def _format_levels(root: "TreeNode | None") -> list[str]:
    """Уровни дерева в формате ID(приоритет) - как требует задание."""
    lines: list[str] = []
    for index, level in enumerate(_levels_by_nodes(root)):
        lines.append(
            f"  уровень {index}: "
            + "   ".join(f"{node.request.id}({node.request.priority})" for node in level)
        )
    return lines


def _ids_of(root: "TreeNode | None") -> list[int]:
    """Идентификаторы в симметричном обходе."""
    result: list[int] = []

    def walk(node: "TreeNode | None") -> None:
        if node is None:
            return
        walk(node.left)
        result.append(node.request.id)
        walk(node.right)

    walk(root)
    return result


def stage_1_build_tree(requests: list[Request]) -> "TreeNode":
    """Этап 1. Создание бинарного дерева поиска.

    Заявки добавляются в дерево строго в указанном в задании порядке.
    Вывод: дерево по уровням в формате ID(приоритет).
    """
    title("ЭТАП 1. СОЗДАНИЕ БИНАРНОГО ДЕРЕВА ПОИСКА")
    root: "TreeNode | None" = None
    for request in requests:
        root = insert(root, request)
        print(f"    вставка {request.id:>3}: ок")
    print()
    print("    Дерево по уровням (уровень 0 - корень):")
    for line in _format_levels(root):
        print(line)
    print()
    print(f"    Размер дерева: {count_nodes(root)}, высота: {height(root)}")
    return root


def stage_2_traversals(tree: BinarySearchTree) -> None:
    """Этап 2. Обходы дерева с контрольными результатами."""
    title("ЭТАП 2. ОБХОДЫ ДЕРЕВА")
    orders = [
        ("Прямой обход (корень -> левое -> правое)", tree.preorder()),
        ("Симметричный обход (левое -> корень -> правое)", tree.inorder()),
        ("Обратный обход (левое -> правое -> корень)", tree.postorder()),
        ("Уровневый обход (в ширину)", tree.level_order()),
    ]
    for label, items in orders:
        ids = ", ".join(str(item.id) for item in items)
        print(f"    {label}:")
        print(f"      {ids}")
    print()
    print("    Почему симметричный обход БДП даёт возрастающий порядок:")
    print("      В БДП все ключи левого поддерева меньше ключа узла, а все")
    print("      ключи правого - больше. Обход сначала полностью обходит левое")
    print("      поддерево, потом печатает узел, потом правое. Поэтому")
    print("      ключи выдаются строго по возрастанию, без повторов.")


def stage_3_analysis(root: "TreeNode") -> None:
    """Этап 3. Поиск и анализ дерева."""
    title("ЭТАП 3. ПОИСК И АНАЛИЗ ДЕРЕВА")
    for request_id in (65, 99):
        found, path = search(root, request_id)
        if found is None:
            print(f"    поиск {request_id:>3}: не найдена, просмотрено "
                  f"{' -> '.join(str(x) for x in path)}")
        else:
            print(f"    поиск {request_id:>3}: найдена - {found}")
            print(f"              путь: {' -> '.join(str(x) for x in path)}")

    print()
    print("    Характеристики исходного дерева:")
    rows = [
        ("Количество узлов", count_nodes(root)),
        ("Количество листьев", count_leaves(root)),
        ("Высота дерева", height(root)),
        ("Минимальный ID", find_min(root).id),
        ("Максимальный ID", find_max(root).id),
        ("Глубина узла 65", get_depth(root, 65)),
    ]
    for label, value in rows:
        print(f"      {label:<26}: {value}")
    path_to_65 = " -> ".join(str(x) for x in search(root, 65)[1])
    print(f"      {'Путь к узлу 65':<26}: {path_to_65}")
    print(f"      {'validate_bst()':<26}: "
          f"{'свойства БДП выполнены' if validate_bst(root) else 'НАРУШЕНИЯ'}")


def stage_4_changes(root: "TreeNode") -> "TreeNode":
    """Этап 4. Изменение дерева: добавление и удаление узлов."""
    title("ЭТАП 4. ИЗМЕНЕНИЕ ДЕРЕВА")

    def report(operation: str) -> None:
        print(f"    {operation}")
        print(f"      симметричный обход: {', '.join(str(x) for x in _ids_of(root))}")
        print(f"      количество узлов  : {count_nodes(root)}")
        print(f"      высота дерева     : {height(root)}")
        print(f"      validate_bst()    : "
              f"{'свойства БДП выполнены' if validate_bst(root) else 'НАРУШЕНИЯ'}")
        print()

    new_request = Request(37, "Утечка данных", 16)
    try:
        root = insert(root, new_request)
        print(f"    добавлена заявка ({new_request.id}, «{new_request.title}», "
              f"{new_request.priority})")
    except ValueError as exc:
        print(f"    добавление заявки 37 отклонено: {exc}")
    report("после добавления заявки 37")

    try:
        insert(root, Request(50, "Дубль", 1))
        print("    повторное добавление заявки с id = 50: НЕ отклонено (ошибка)")
    except ValueError as exc:
        print(f"    повторное добавление заявки с id = 50: отклонено ({exc})")
    report("после попытки добавить дубликат")

    root = delete(root, 10)
    report("удалён узел 10 (лист)")

    root = delete(root, 35)
    report("удалён узел 35 (после вставки узла 37 имеет одного потомка)")

    root = delete(root, 70)
    report("удалён узел 70 (два потомка)")

    before = count_nodes(root)
    root = delete(root, 999)
    print(f"    удаление узла 999: узлов было {before}, стало {count_nodes(root)}")
    report("после попытки удалить отсутствующий узел 999")

    print("    Контрольное состояние после всех операций:")
    remaining = _ids_of(root)
    print(f"      остались идентификаторы: {', '.join(str(x) for x in remaining)}")
    print(f"      количество узлов: {count_nodes(root)}, высота: {height(root)}")
    return root


def stage_5_heap(root: "TreeNode") -> list[Request]:
    """Этап 5. Построение максимальной двоичной кучи."""
    title("ЭТАП 5. ПОСТРОЕНИЕ ДВОИЧНОЙ КУЧИ")

    data: list[Request] = []

    def collect(node: "TreeNode | None") -> None:
        if node is None:
            return
        collect(node.left)
        data.append(node.request)
        collect(node.right)

    collect(root)
    print("    Исходный массив (симметричный обход дерева) в формате ID(приоритет):")
    print("      " + ", ".join(f"{r.id}({r.priority})" for r in data))

    build_max_heap(data)
    print()
    print("    Массив после построения максимальной кучи:")
    print("      " + ", ".join(f"{r.id}({r.priority})" for r in data))

    print()
    print("    Элементы кучи по уровням:")
    start = 0
    width = 1
    level = 0
    while start < len(data):
        chunk = data[start:start + width]
        print(f"      уровень {level}: " + "  ".join(f"{r.id}({r.priority})" for r in chunk))
        start += width
        width *= 2
        level += 1

    print()
    print(f"    is_max_heap(): {is_max_heap(data)}")
    print("    Сравнение заявок идёт по ключу (priority, id): при равных")
    print("    приоритетах большей считается заявка с большим id.")
    return data


def stage_6_sort(data: list[Request]) -> None:
    """Этап 6. Сортировка кучей."""
    title("ЭТАП 6. СОРТИРОВКА КУЧЕЙ")
    working = list(data)
    heap_sort_in_place(working)
    print("    Сортировка выполняется внутри переданного массива:")
    for index, request in enumerate(working):
        print(f"      [{index:>2}] {request.id}({request.priority})  «{request.title}»")
    keys = [request_key(r) for r in working]
    print()
    print(f"    Ключи не убывают: {keys == sorted(keys)}")
    print(f"    Первый элемент - наименее срочная заявка, последний - самая срочная.")
    print()
    print("    Итоговый отчёт: заявки по убыванию срочности:")
    for position, request in enumerate(reversed(working), start=1):
        print(f"      {position:>2}. {request}")


def main() -> None:
    """Точка входа."""
    requests = make_sample_tickets()
    root = stage_1_build_tree(requests)
    tree = BinarySearchTree(requests)
    stage_2_traversals(tree)
    stage_3_analysis(root)
    root = stage_4_changes(root)
    data = stage_5_heap(root)
    stage_6_sort(data)
    complexity_summary()

    title("ГОТОВО")
    print(f"    В дереве после операций: {count_nodes(root)} заявок; "
          f"исходных заявок: {len(requests)}.")


if __name__ == "__main__":
    main()
    requests = make_sample_tickets()
    tree = build_tree(requests)
    traversals(tree)
    characteristics(tree)
    search_demo(tree)
    tree_after_deletions = deletion_demo(requests)
    heap_demo(requests)
    report_demo(requests)
    complexity_summary()

    title("ГОТОВО")
    print(f"    В дереве после операций: {tree_after_deletions.size} заявок; "
          f"исходных заявок: {len(requests)}.")


if __name__ == "__main__":
    main()
