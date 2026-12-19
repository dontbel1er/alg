"""Демонстрационная программа задания «Маршруты кампуса».

Запуск:  python main.py

Сценарий:
    0. этапы технического задания на исходном графе (7 вершин, 13 рёбер):
       свойства графа, операции класса, представления, степени, маршруты;
    1. модель графа кампуса: вершины, рёбра, типы маршрутов;
    2. список смежности и матрица смежности (два представления);
    3. обходы в ширину (BFS) и в глубину (DFS);
    4. связность и компоненты связности;
    5. алгоритм Дейкстры из выбранной вершины;
    6. алгоритм Беллмана-Форда: отрицательные веса и отрицательный цикл;
    7. алгоритм Флойда-Уоршелла: матрица расстояний, все пары путей,
       восстановление пути по матрице предков, диаметр и эксцентриситеты;
    8. минимальное остовное дерево: Краскал и Прим;
    9. топологическая сортировка ациклического ориентированного подграфа;
   10. сводка по сложности алгоритмов.
"""

from __future__ import annotations

import sys

from graph import (
    DSU,
    Graph,
    has_cycle,
    has_loops,
    has_multiple_edges,
    is_cycle,
    is_simple_path,
    is_strongly_connected,
    is_valid_walk,
    is_weakly_connected,
    to_adjacency_list,
    to_adjacency_matrix,
    to_edge_list,
    to_weight_matrix,
    walk_weight,
)
from model import (
    CAMPUS_ROUTE_ORDER,
    EdgeKind,
    make_campus_dag,
    make_campus_graph,
    make_delta_graph,
    make_task_graph,
)

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")


def title(text: str) -> None:
    """Печать заголовка раздела."""
    print()
    print("=" * 78)
    print(text)
    print("=" * 78)


def sub(text: str) -> None:
    """Печать подзаголовка."""
    print()
    print(f"-- {text} " + "-" * max(0, 74 - len(text)))


def format_value(value: float) -> str:
    """Привести расстояние к читаемому виду."""
    if value == float("inf"):
        return "inf"
    return str(int(value))


# ----------------------------------------------------------------------
# Разделы демонстрации
# ----------------------------------------------------------------------


def show_model(graph: Graph) -> None:
    """Шаг 1. Модель графа: вершины, рёбра, типы маршрутов."""
    title("1. МОДЕЛЬ ГРАФА КАМПУСА")
    print(f"    Вершин: {len(graph.vertices)}, рёбер: {len(graph.edges)}, "
          f"ориентированный: {graph.directed}")
    print()
    print("    Вершины (объекты кампуса):")
    for index, vertex in enumerate(graph.vertices.values(), start=1):
        print(f"      {index:>2}. {vertex.id:<8} {vertex.name:<24} "
              f"степень {graph.degree(vertex.id)}")
    print()
    print("    Рёбра (маршруты):")
    print(f"      {'№':>3} {'от':<8} {'до':<8} {'вес, мин':>9}  тип")
    for index, edge in enumerate(graph.edges, start=1):
        print(f"      {index:>3} {edge.u:<8} {edge.v:<8} {edge.weight:>9}  {edge.kind}")
    walk = sum(1 for edge in graph.edges if edge.kind is EdgeKind.WALK)
    transit = len(graph.edges) - walk
    print()
    print(f"    Пешеходных маршрутов: {walk}, транспортных: {transit}")
    print(f"    Диапазон весов: {min(e.weight for e in graph.edges)}"
          f"-{max(e.weight for e in graph.edges)} мин")


def show_representations(graph: Graph) -> None:
    """Шаг 2. Список смежности и матрица смежности."""
    title("2. ДВА ПРЕДСТАВЛЕНИЯ ГРАФА")
    sub("2.1. Список смежности (dict[str, list[tuple[str, int]]])")
    print(graph.format_adjacency_list())
    sub("2.2. Матрица смежности (dict[str, dict[str, float]])")
    print(graph.format_matrix())
    sub("2.3. Перестроение представлений и проверка согласованности")
    matrix = graph.to_matrix()
    adj = graph.to_adjacency_list()
    consistent = True
    for u in graph.vertex_ids():
        for v in graph.vertex_ids():
            if u == v:
                continue  # на диагонали матрицы 0 (путь от вершины к самой себе)
            in_matrix = matrix[u][v] != float("inf")
            in_list = any(other == v for other, _ in adj[u])
            if in_matrix != in_list:
                consistent = False
    print(f"    to_matrix(): строк {len(matrix)}, столбцов {len(matrix[graph.vertex_ids()[0]])}")
    print(f"    to_adjacency_list(): вершин {len(adj)}, "
          f"всего записей о смежности {sum(len(v) for v in adj.values())}")
    print(f"    Представления согласованы: {'да' if consistent else 'нет'}")


def show_traversals(graph: Graph) -> None:
    """Шаг 3. BFS и DFS."""
    title("3. ОБХОДЫ ГРАФА (BFS и DFS)")
    start = "MAIN"
    bfs_order = graph.bfs(start)
    dfs_order = graph.dfs(start)
    sub(f"3.1. Обход в ширину (BFS) из вершины {start}")
    for index, vid in enumerate(bfs_order, start=1):
        print(f"      {index:>2}. {vid:<8} {graph.name(vid)}")
    print(f"    Всего посещено вершин: {len(bfs_order)} из {len(graph.vertices)}")
    sub(f"3.2. Обход в глубину (DFS) из вершины {start}")
    for index, vid in enumerate(dfs_order, start=1):
        print(f"      {index:>2}. {vid:<8} {graph.name(vid)}")
    print(f"    Всего посещено вершин: {len(dfs_order)} из {len(graph.vertices)}")
    print(f"    Порядки обходов совпадают: {'да' if bfs_order == dfs_order else 'нет'}")


def show_connectivity(graph: Graph) -> None:
    """Шаг 4. Связность и компоненты связности."""
    title("4. СВЯЗНОСТЬ И КОМПОНЕНТЫ СВЯЗНОСТИ")
    components = graph.connected_components()
    print(f"    Граф связен: {'да' if graph.is_connected() else 'нет'}")
    print(f"    Число компонент связности: {len(components)}")
    for index, component in enumerate(components, start=1):
        print(f"      Компонента {index} ({len(component)} верш.): "
              + ", ".join(component))


def show_dijkstra(graph: Graph) -> None:
    """Шаг 5. Алгоритм Дейкстры."""
    title("5. АЛГОРИТМ ДЕЙКСТРЫ (из одной вершины)")
    source = "MAIN"
    dist, parent = graph.dijkstra(source)
    print(f"    Источник: {source} - {graph.name(source)}")
    print(f"    {'вершина':<10} {'имя':<24} {'расстояние, мин':>15}  предок")
    for vid in graph.vertex_ids():
        value = format_value(dist[vid])
        prev = parent[vid] if parent[vid] else "-"
        print(f"    {vid:<10} {graph.name(vid):<24} {value:>15}  {prev}")
    sub("5.1. Восстановленные кратчайшие пути из MAIN")
    for target in ("LIB", "LAB", "CANTEEN", "DORM", "SPORT"):
        path = graph.dijkstra_path(source, target)
        weight = graph.path_weight(path)
        print(f"    {source} -> {target}: {' -> '.join(path)}   (вес пути {weight} мин)")
    sub("5.2. Кратчайший путь до самой удалённой вершины")
    farthest = max(
        (vid for vid in graph.vertex_ids() if vid != source),
        key=lambda vid: dist[vid],
    )
    path = graph.dijkstra_path(source, farthest)
    print(f"    Самая удалённая вершина: {farthest} ({graph.name(farthest)}), "
          f"расстояние {format_value(dist[farthest])} мин")
    print(f"    Путь: {' -> '.join(path)}")


def show_bellman_ford() -> None:
    """Шаг 6. Алгоритм Беллмана-Форда."""
    title("6. АЛГОРИТМ БЕЛЛМАНА-ФОРДА (отрицательные веса)")
    sub("6.1. Граф с дельта-весами без отрицательного цикла")
    graph = make_delta_graph(with_negative_cycle=False)
    dist, parent, cycle = graph.bellman_ford("MAIN")
    print(f"    {'вершина':<10} {'расстояние, мин':>17}  предок")
    for vid in graph.vertex_ids():
        prev = parent[vid] if parent[vid] else "-"
        print(f"    {vid:<10} {format_value(dist[vid]):>17}  {prev}")
    print(f"    Отрицательные циклы: {'обнаружены' if cycle else 'не обнаружены'}")
    path = graph.bellman_ford_path("MAIN", "PARK")
    print(f"    Путь MAIN -> PARK: {' -> '.join(path)} "
          f"(вес {graph.path_weight(path)} мин)")
    sub("6.2. Граф с отрицательным циклом MAIN -> LIB -> MAIN (сумма -5 мин)")
    cyclic = make_delta_graph(with_negative_cycle=True)
    dist_c, parent_c, cycle_c = cyclic.bellman_ford("MAIN")
    print(f"    {'вершина':<10} {'расстояние, мин':>17}  предок")
    for vid in cyclic.vertex_ids():
        prev = parent_c[vid] if parent_c[vid] else "-"
        print(f"    {vid:<10} {format_value(dist_c[vid]):>17}  {prev}")
    print(f"    Вершины, затронутые отрицательным циклом: {', '.join(cycle_c)}")
    print("    Вывод: расстояния до этих вершин не определены - "
          "цикл можно повторять бесконечно и получать всё меньшее время.")


def show_floyd_warshall(graph: Graph) -> None:
    """Шаг 7. Алгоритм Флойда-Уоршелла."""
    title("7. АЛГОРИТМ ФЛОЙДА-УОРШЕЛЛА (все пары вершин)")
    dist, pred = graph.floyd_warshall()
    sub("7.1. Матрица кратчайших расстояний")
    ids = graph.vertex_ids()
    print("            " + " ".join(f"{vid:>6}" for vid in ids))
    for u in ids:
        cells = " ".join(f"{format_value(dist[u][v]):>6}" for v in ids)
        print(f"    {u:<8}{cells}")
    sub("7.2. Матрица предков (предпоследняя вершина пути u -> v)")
    print("            " + " ".join(f"{vid:>6}" for vid in ids))
    for u in ids:
        cells = " ".join(
            f"{(pred[u][v] if pred[u][v] else '-'):>6}" for v in ids
        )
        print(f"    {u:<8}{cells}")
    sub("7.3. Пример восстановления пути по матрице предков: MAIN -> DORM")
    source, target = "MAIN", "DORM"
    print(f"    Расстояние по Флойду-Уоршеллу: {format_value(dist[source][target])} мин")
    print("    Шаг восстановления (идём от цели к источнику по предкам):")
    current = target
    step = 1
    while current != source:
        previous = pred[source][current]
        print(f"      {step}. предок {current} по пути из {source} - это {previous}")
        current = previous
        step += 1
    path = graph.floyd_warshall_path(source, target)
    print(f"    Восстановленный путь: {' -> '.join(path)}")
    print(f"    Сумма весов рёбер пути: {graph.path_weight(path)} мин "
          f"(совпадает с расстоянием: "
          f"{'да' if graph.path_weight(path) == dist[source][target] else 'нет'})")
    sub("7.4. Все пары кратчайших путей")
    all_paths = graph.all_pairs_paths()
    for u in ids:
        print(f"    Из {u}:")
        for v in ids:
            if u == v:
                continue
            path = all_paths[u][v]
            text = " -> ".join(path) if path else "нет пути"
            print(f"      {u} -> {v:<8} {format_value(dist[u][v]):>4} мин   {text}")


def show_diameter(graph: Graph) -> None:
    """Шаг 8. Диаметр и эксцентриситеты."""
    title("8. ДИАМЕТР И ЭКСЦЕНТРИСИТЕТЫ ВЕРШИН")
    ecc = graph.eccentricity()
    diameter = graph.diameter()
    print(f"    {'вершина':<10} {'имя':<24} {'эксцентриситет, мин':>20}")
    for vid in graph.vertex_ids():
        print(f"    {vid:<10} {graph.name(vid):<24} {format_value(ecc[vid]):>20}")
    print()
    print(f"    Диаметр графа (максимальный эксцентриситет): {format_value(diameter)} мин")
    center = [vid for vid in graph.vertex_ids() if ecc[vid] == diameter]
    print(f"    Вершины с максимальным эксцентриситетом: {', '.join(center)}")


def show_mst(graph: Graph) -> None:
    """Шаг 9. Минимальное остовное дерево."""
    title("9. МИНИМАЛЬНОЕ ОСТОВНОЕ ДЕРЕВО")
    sub("9.1. Работа DSU: какие рёбра Краскал берёт, а какие отбрасывает")
    dsu = DSU(graph.vertices)
    taken = 0
    for edge in sorted(graph.edges, key=lambda item: item.weight):
        merged = dsu.union(edge.u, edge.v)
        if merged:
            taken += 1
            decision = "включено в остов"
        else:
            decision = "отброшено: вершины уже связаны (замкнулся бы цикл)"
        print(f"      {edge.u:<8} - {edge.v:<8} {edge.weight:>3} мин   {decision}")
    print(f"    Выбрано рёбер: {taken} (в остовном дереве {len(graph.vertices) - 1})")
    sub("9.2. Алгоритм Краскала")
    kruskal_weight, kruskal_edges = graph.kruskal_mst()
    print(f"    Вес остова: {kruskal_weight} мин")
    for edge in kruskal_edges:
        print(f"      {edge.u:<8} - {edge.v:<8} {edge.weight:>3} мин  ({edge.kind})")
    sub("9.3. Алгоритм Прима")
    prim_weight, prim_edges = graph.prim_mst("MAIN")
    print(f"    Вес остова: {prim_weight} мин")
    for edge in prim_edges:
        print(f"      {edge.u:<8} - {edge.v:<8} {edge.weight:>3} мин  ({edge.kind})")
    print()
    print(f"    Веса остовов совпадают: {'да' if kruskal_weight == prim_weight else 'нет'} "
          f"({kruskal_weight} = {prim_weight})")


def show_topological_sort() -> None:
    """Шаг 10. Топологическая сортировка."""
    title("10. ТОПОЛОГИЧЕСКАЯ СОРТИРОВКА (АЛГОРИТМ КАНА)")
    sub("10.1. Ациклический ориентированный подграф кампуса")
    dag = make_campus_dag()
    print(f"    Вершин: {len(dag.vertices)}, рёбер: {len(dag.edges)}, "
          f"ориентированный: {dag.directed}")
    print(f"    Порядок объектов (основа ориентации): {' -> '.join(CAMPUS_ROUTE_ORDER)}")
    order = dag.topological_sort()
    print(f"    Топологический порядок: {' -> '.join(order)}")
    print("    Проверка: для каждого ребра u -> v вершина u идёт раньше v: "
          f"{'верно' if _is_ordered(dag, order) else 'неверно'}")
    sub("10.2. Кратчайшие пути в DAG за O(V + E) и сверка с Флойдом")
    dag_dist, _ = dag.shortest_paths_dag("PARK")
    floyd_dist, _ = dag.floyd_warshall()
    same = all(dag_dist[u] == floyd_dist["PARK"][u] for u in dag.vertex_ids())
    print(f"    {'вершина':<10} {'DAG, O(V+E)':>13} {'Флойд-Уоршелл':>16}")
    for vid in dag.vertex_ids():
        print(f"    {vid:<10} {format_value(dag_dist[vid]):>13} "
              f"{format_value(floyd_dist['PARK'][vid]):>16}")
    print(f"    Результаты совпадают: {'да' if same else 'нет'}")
    sub("10.3. Обработка графа с циклом")
    cyclic = make_campus_graph(directed=True)
    cyclic.add_edge("LIB", "MAIN", 4, EdgeKind.WALK)  # замыкаем цикл MAIN -> LIB -> MAIN
    try:
        cyclic.topological_sort()
        print("    Цикл не обнаружен (ошибка)")
    except Exception as exc:  # noqa: BLE001 - демонстрация обработки исключения
        print(f"    Обнаружена ошибка: {type(exc).__name__}: {exc}")
    print("    Вывод: алгоритм Кана корректно сообщает о невозможности "
          "топологической сортировки.")


def _is_ordered(graph: Graph, order: list[str]) -> bool:
    """Проверить, что порядок является топологическим для графа."""
    position = {vid: index for index, vid in enumerate(order)}
    for edge in graph.edges:
        if position[edge.u] > position[edge.v]:
            return False
    return True


def show_complexity() -> None:
    """Шаг 11. Сводка по сложности."""
    title("11. СВОДКА ПО СЛОЖНОСТИ АЛГОРИТМОВ")
    rows = [
        ("BFS / DFS", "O(V + E)", "список смежности", "обход, компоненты связности"),
        ("Дейкстра (куча)", "O((V + E) log V)", "список смежности", "веса >= 0, один источник"),
        ("Беллман-Форд", "O(V * E)", "список смежности", "есть отрицательные веса"),
        ("Флойд-Уоршелл", "O(V^3)", "матрица смежности", "все пары вершин"),
        ("Краскал", "O(E log E)", "список рёбер + DSU", "минимальный остов"),
        ("Прим", "O(V^2)", "список смежности", "минимальный остов"),
        ("Кана", "O(V + E)", "список смежности", "топологическая сортировка"),
        ("Пути в DAG", "O(V + E)", "список смежности", "ациклический граф"),
    ]
    header = f"    {'алгоритм':<22} {'сложность':<16} {'представление':<22} применимость"
    print(header)
    print("    " + "-" * (len(header) - 4))
    for name, complexity, representation, usage in rows:
        print(f"    {name:<22} {complexity:<16} {representation:<22} {usage}")
    print()
    print("    Обозначения: V - число вершин, E - число рёбер.")


def show_task_stages() -> None:
    """Этапы 1-5 технического задания на исходном графе.

    Исходный набор: 7 вершин (A-G) и 13 ориентированных рёбер,
    которые добавляются строго в указанном в задании порядке.
    """
    title("ЭТАПЫ ТЕХНИЧЕСКОГО ЗАДАНИЯ: ИСХОДНЫЙ ГРАФ")
    graph = make_task_graph()

    sub("Исходные данные")
    print(f"    Вершин: {graph.vertex_count()}, рёбер: {graph.edge_count()}")
    for vid in graph.vertex_ids():
        print(f"      {vid} - {graph.name(vid)}")
    print()
    for number, (u, v, weight) in enumerate(to_edge_list(graph), start=1):
        print(f"      {number:>2}. {u} -> {v}   вес {weight}")

    sub("Этап 1. Основные понятия графов")
    print(f"    ориентированный                : {'да' if graph.directed else 'нет'}")
    print("    взвешенный                     : да")
    print(f"    петли                          : {'есть' if has_loops(graph) else 'нет'}")
    print(
        f"    кратные рёбра                  : "
        f"{'есть' if has_multiple_edges(graph) else 'нет'}"
    )
    print(f"    циклы                          : {'есть' if has_cycle(graph) else 'нет'}")
    print(
        f"    слабосвязный                   : "
        f"{'да' if is_weakly_connected(graph) else 'нет'}"
    )
    print(
        f"    сильносвязный                  : "
        f"{'да' if is_strongly_connected(graph) else 'нет'}"
    )

    sub("Этап 2. Проверка операций класса")
    try:
        graph.add_edge("A", "B", 3)
        print("    повторное добавление A -> B    : добавлено (ошибка)")
    except ValueError as exc:
        print(f"    повторное добавление A -> B    : отклонено ({exc})")
    try:
        graph.add_edge("A", "A", 1)
        print("    петля A -> A                   : добавлена (ошибка)")
    except ValueError as exc:
        print(f"    петля A -> A                   : отклонена ({exc})")
    try:
        graph.add_edge("X", "B", 1)
        print("    ребро из отсутствующей X       : добавлено (ошибка)")
    except KeyError as exc:
        print(f"    ребро из отсутствующей X       : отклонено ({exc})")
    removed = graph.remove_edge("A", "E")
    print(f"    удалено A -> E                 : {removed}, рёбер стало {graph.edge_count()}")
    graph.add_edge("A", "E", 15)
    print(f"    возвращено A -> E (вес 15)     : рёбер снова {graph.edge_count()}")

    sub("Этап 3. Представления графа")
    print("    3.1. Список рёбер:")
    for u, v, weight in to_edge_list(graph):
        print(f"      ({u}, {v}, {weight})")
    print()
    print("    3.2. Список смежности (соседи в алфавитном порядке):")
    for vid, neighbours in to_adjacency_list(graph).items():
        row = ", ".join(f"{other}({weight})" for other, weight in neighbours)
        print(f"      {vid}: {row}")
    print()
    print("    3.3. Матрица смежности (1 - ребро есть, 0 - ребра нет):")
    order = graph.vertex_ids()
    print("        " + " ".join(f"{vid:>2}" for vid in order))
    matrix = to_adjacency_matrix(graph)
    for vid in order:
        print(f"      {vid} " + " ".join(f"{matrix[vid][other]:>2}" for other in order))
    print()
    print("    3.4. Начальная матрица весов D[i][j]:")
    weights = to_weight_matrix(graph)
    print("        " + " ".join(f"{vid:>4}" for vid in order))
    for vid in order:
        row = " ".join(
            f"{'inf' if weights[vid][other] == float('inf') else int(weights[vid][other]):>4}"
            for other in order
        )
        print(f"      {vid} {row}")

    sub("Этап 4. Степени вершин")
    print(f"    {'вершина':<10} {'исходящая':>10} {'входящая':>10}")
    out_sum = in_sum = 0
    for vid in order:
        out_degree = graph.out_degree(vid)
        in_degree = graph.in_degree(vid)
        out_sum += out_degree
        in_sum += in_degree
        print(f"    {vid:<10} {out_degree:>10} {in_degree:>10}")
    print(f"    сумма исходящих степеней = {out_sum}, сумма входящих = {in_sum}")
    sources = [vid for vid in order if graph.in_degree(vid) == 0]
    sinks = [vid for vid in order if graph.out_degree(vid) == 0]
    print(f"    Источники (нулевая входящая): {', '.join(sources) or 'нет'}")
    print(f"    Стоки (нулевая исходящая):    {', '.join(sinks) or 'нет'}")

    sub("Этап 5. Маршруты, пути и циклы")
    checks = [
        ("A -> B -> C -> D -> E -> F", ["A", "B", "C", "D", "E", "F"]),
        ("B -> C -> D -> B", ["B", "C", "D", "B"]),
        ("A -> D -> E", ["A", "D", "E"]),
        ("A -> B -> C -> B", ["A", "B", "C", "B"]),
    ]
    for title_line, vertices in checks:
        print(f"    {title_line}")
        print(f"      допустимый маршрут : {'да' if is_valid_walk(graph, vertices) else 'нет'}")
        print(f"      простой путь        : {'да' if is_simple_path(vertices) else 'нет'}")
        print(f"      цикл               : {'да' if is_cycle(graph, vertices) else 'нет'}")
        print(f"      рёбер в маршруте    : {len(vertices) - 1}")
        weight = walk_weight(graph, vertices)
        print(f"      вес маршрута       : {'нет маршрута' if weight is None else weight}")
        print()


def main() -> None:
    """Точка входа: выполнить все демонстрационные шаги."""
    show_task_stages()
    graph = make_campus_graph()
    show_model(graph)
    show_representations(graph)
    show_traversals(graph)
    show_connectivity(graph)
    show_dijkstra(graph)
    show_bellman_ford()
    show_floyd_warshall(graph)
    show_diameter(graph)
    show_mst(graph)
    show_topological_sort()
    show_complexity()
    print()
    print("=" * 78)
    print("ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
    print("=" * 78)


if __name__ == "__main__":
    main()
