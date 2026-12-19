"""Автотесты задания «Маршруты кампуса».

Запуск:  python -m unittest -v test_graphs

Проверяются:
    * корректность обходов BFS и DFS на известном графе;
    * корректность кратчайших путей Дейкстры и Беллмана-Форда, в том числе
      на графе с отрицательным ребром и на графе с отрицательным циклом;
    * совпадение результатов Флойда-Уоршелла с результатами Дейкстры,
      запущенной из каждой вершины (перекрёстная проверка);
    * восстановление пути: сумма весов рёбер пути равна найденному расстоянию;
    * минимальность остовных деревьев Краскала и Прима;
    * топологическая сортировка на ациклическом графе и обработка цикла;
    * согласованность матрицы смежности и списка смежности.
"""

from __future__ import annotations

import sys
import unittest

from graph import INF, CycleError, DSU, Graph
from graph import (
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
    Edge,
    EdgeKind,
    Vertex,
    make_campus_dag,
    make_campus_graph,
    make_delta_graph,
    make_task_graph,
)

for stream in (sys.stdout, sys.stderr):  # единая кодировка вывода на Windows
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def reference_prim_weight(graph: Graph) -> int:
    """Независимая реализация Прима за O(V^2) - эталон для проверки веса остова."""
    ids = graph.vertex_ids()
    best = {vid: INF for vid in ids}
    used = {ids[0]}
    total = 0
    for _ in range(len(ids) - 1):
        for u in used:
            for v, weight in graph.adjacency_list()[u]:
                if v not in used and weight < best[v]:
                    best[v] = weight
        pick = min((vid for vid in ids if vid not in used), key=lambda vid: best[vid])
        total += int(best[pick])
        used.add(pick)
    return total


class TestModel(unittest.TestCase):
    """Модель: вершины, рёбра, типы маршрутов, состав демонстрационного графа."""

    def test_campus_graph_shape(self) -> None:
        graph = make_campus_graph()
        self.assertEqual(len(graph.vertices), 10)
        self.assertEqual(len(graph.edges), 23)
        self.assertFalse(graph.directed)

    def test_edge_kinds_are_present(self) -> None:
        graph = make_campus_graph()
        kinds = {edge.kind for edge in graph.edges}
        self.assertIn(EdgeKind.WALK, kinds)
        self.assertIn(EdgeKind.TRANSIT, kinds)

    def test_weights_are_positive_and_varied(self) -> None:
        graph = make_campus_graph()
        weights = {edge.weight for edge in graph.edges}
        self.assertTrue(all(weight > 0 for weight in weights))
        self.assertGreaterEqual(len(weights), 5)  # веса различаются

    def test_vertex_and_edge_repr(self) -> None:
        vertex = Vertex("X", "Проверка")
        edge = Edge("X", "Y", 4, EdgeKind.WALK)
        self.assertIn("X", str(vertex))
        self.assertIn("Проверка", str(vertex))
        self.assertIn("4", str(edge))
        self.assertIn("пешком", str(edge))

    def test_add_edge_rejects_unknown_vertices_and_loops(self) -> None:
        graph = make_campus_graph()
        with self.assertRaises(KeyError):
            graph.add_edge("MAIN", "NO_SUCH", 5)
        with self.assertRaises(ValueError):
            graph.add_edge("MAIN", "MAIN", 5)


class TestRepresentations(unittest.TestCase):
    """Список смежности и матрица смежности должны быть согласованы."""

    def setUp(self) -> None:
        self.graph = make_campus_graph()

    def test_matrix_and_adjacency_list_are_consistent(self) -> None:
        matrix = self.graph.to_matrix()
        adj = self.graph.to_adjacency_list()
        for u in self.graph.vertex_ids():
            for v in self.graph.vertex_ids():
                if u == v:
                    continue
                in_matrix = matrix[u][v] != INF
                in_list = any(other == v for other, _ in adj[u])
                self.assertEqual(in_matrix, in_list, f"пара {u} -> {v}")

    def test_matrix_is_symmetric_for_undirected_graph(self) -> None:
        matrix = self.graph.to_matrix()
        for u in self.graph.vertex_ids():
            for v in self.graph.vertex_ids():
                self.assertEqual(matrix[u][v], matrix[v][u])

    def test_rebuild_does_not_change_content(self) -> None:
        before_adj = self.graph.to_adjacency_list()
        before_matrix = self.graph.to_matrix()
        after_adj = self.graph.to_adjacency_list()
        after_matrix = self.graph.to_matrix()
        self.assertEqual(before_adj, after_adj)
        self.assertEqual(before_matrix, after_matrix)

    def test_has_edge_and_weight(self) -> None:
        self.assertTrue(self.graph.has_edge("MAIN", "LIB"))
        self.assertTrue(self.graph.has_edge("LIB", "MAIN"))
        self.assertFalse(self.graph.has_edge("MAIN", "LAB"))
        self.assertEqual(self.graph.edge_weight("MAIN", "LIB"), 5)
        self.assertIsNone(self.graph.edge_weight("MAIN", "LAB"))

    def test_parallel_edges_use_minimum_weight(self) -> None:
        # Между MAIN и CANTEEN есть пешеходное ребро (6) и транспортное (3).
        self.assertEqual(self.graph.edge_weight("MAIN", "CANTEEN"), 3)
        canteen_entries = [
            1 for other, _ in self.graph.adjacency_list()["MAIN"] if other == "CANTEEN"
        ]
        self.assertEqual(len(canteen_entries), 2)  # оба параллельных ребра в списке
        self.assertEqual(len(self.graph.neighbors("MAIN")), 5)  # сосед без повторов

    def test_degree_and_neighbors(self) -> None:
        self.assertEqual(self.graph.degree("MAIN"), 6)
        self.assertEqual(self.graph.degree("LAB"), 3)
        self.assertIn("LIB", self.graph.neighbors("MAIN"))
        self.assertEqual(len(self.graph.neighbors("LIB")), 5)

    def test_format_helpers_produce_text(self) -> None:
        self.assertIn("MAIN", self.graph.format_adjacency_list())
        self.assertIn("inf", self.graph.format_matrix())
        self.assertEqual(len(self.graph.matrix_rows()), len(self.graph.vertices))


class TestTraversals(unittest.TestCase):
    """BFS и DFS на известном графе из шести вершин."""

    def setUp(self) -> None:
        # 1 -- 2 -- 3
        # |    |
        # 4 -- 5 -- 6
        self.graph = Graph(
            vertices=[
                Vertex("1", "Первая"),
                Vertex("2", "Вторая"),
                Vertex("3", "Третья"),
                Vertex("4", "Четвёртая"),
                Vertex("5", "Пятая"),
                Vertex("6", "Шестая"),
            ]
        )
        for u, v in ((1, 2), (2, 3), (1, 4), (4, 5), (5, 6), (2, 5)):
            self.graph.add_edge(str(u), str(v), 1)

    def test_bfs_order(self) -> None:
        self.assertEqual(self.graph.bfs("1"), ["1", "2", "4", "3", "5", "6"])

    def test_dfs_order(self) -> None:
        # Порядок совпадает с рекурсивным DFS: 1 -> 2 -> 3 -> 5 -> 4 -> 6.
        self.assertEqual(self.graph.dfs("1"), ["1", "2", "3", "5", "4", "6"])

    def test_bfs_and_dfs_visit_all_vertices(self) -> None:
        for start in self.graph.vertex_ids():
            self.assertEqual(len(self.graph.bfs(start)), 6)
            self.assertEqual(len(self.graph.dfs(start)), 6)
            self.assertEqual(set(self.graph.bfs(start)), set(self.graph.vertex_ids()))

    def test_bfs_from_unreachable_component(self) -> None:
        self.graph.add_vertex(Vertex("7", "Седьмая"))
        self.graph.add_vertex(Vertex("8", "Восьмая"))
        self.graph.add_edge("7", "8", 2)
        self.assertEqual(self.graph.bfs("7"), ["7", "8"])
        self.assertEqual(len(self.graph.bfs("1")), 6)

    def test_connected_components(self) -> None:
        self.graph.add_vertex(Vertex("9", "Девятая"))
        self.graph.add_vertex(Vertex("10", "Десятая"))
        self.graph.add_edge("9", "10", 4)
        components = self.graph.connected_components()
        self.assertEqual(len(components), 2)
        self.assertEqual(sorted(len(component) for component in components), [2, 6])
        self.assertFalse(self.graph.is_connected())

    def test_campus_graph_is_connected(self) -> None:
        graph = make_campus_graph()
        self.assertTrue(graph.is_connected())
        self.assertEqual(len(graph.connected_components()), 1)
        self.assertEqual(len(graph.connected_components()[0]), 10)


class TestDijkstra(unittest.TestCase):
    """Алгоритм Дейкстры."""

    def setUp(self) -> None:
        self.graph = make_campus_graph()

    def test_known_distances(self) -> None:
        dist, _ = self.graph.dijkstra("MAIN")
        self.assertEqual(dist["MAIN"], 0)
        self.assertEqual(dist["AUD"], 3)
        self.assertEqual(dist["CANTEEN"], 3)
        self.assertEqual(dist["LIB"], 5)
        self.assertEqual(dist["TECH"], 7)
        self.assertEqual(dist["LAB"], 9)
        self.assertEqual(dist["DORM"], 12)
        self.assertEqual(dist["SPORT"], 12)

    def test_path_weight_equals_distance(self) -> None:
        dist, _ = self.graph.dijkstra("MAIN")
        for target in self.graph.vertex_ids():
            path = self.graph.dijkstra_path("MAIN", target)
            self.assertEqual(path[0], "MAIN")
            self.assertEqual(path[-1], target)
            self.assertEqual(self.graph.path_weight(path), dist[target])

    def test_dijkstra_matches_bellman_ford(self) -> None:
        dijkstra_dist, _ = self.graph.dijkstra("LIB")
        bellman_dist, _, _ = self.graph.bellman_ford("LIB")
        self.assertEqual(dijkstra_dist, bellman_dist)

    def test_unreachable_vertex_has_infinite_distance(self) -> None:
        graph = Graph(vertices=[Vertex("A", "A"), Vertex("B", "B")])
        graph.add_edge("A", "B", 3)
        dist, _ = graph.dijkstra("A")
        self.assertEqual(dist["B"], 3)
        graph.add_vertex(Vertex("C", "C"))
        dist, _ = graph.dijkstra("A")
        self.assertEqual(dist["C"], INF)


class TestBellmanFord(unittest.TestCase):
    """Алгоритм Беллмана-Форда: отрицательные веса и отрицательные циклы."""

    def test_negative_edge_without_cycle(self) -> None:
        graph = make_delta_graph(with_negative_cycle=False)
        dist, _, cycle = graph.bellman_ford("MAIN")
        self.assertEqual(cycle, [])
        self.assertEqual(dist["LIB"], -4)
        self.assertEqual(dist["AUD"], -1)
        self.assertEqual(dist["CANTEEN"], -2)
        self.assertEqual(dist["PARK"], 3)

    def test_negative_cycle_is_detected(self) -> None:
        graph = make_delta_graph(with_negative_cycle=True)
        dist, _, cycle = graph.bellman_ford("MAIN")
        self.assertTrue(cycle, "отрицательный цикл должен быть найден")
        self.assertIn("LIB", cycle)
        self.assertIn("MAIN", cycle)

    def test_negative_cycle_makes_distances_unreliable(self) -> None:
        # После V-1 итераций расстояние до вершины цикла ещё можно уменьшить.
        graph = make_delta_graph(with_negative_cycle=True)
        directed_edges = graph._directed_edges()
        dist = {vid: INF for vid in graph.vertex_ids()}
        dist["MAIN"] = 0
        for _ in range(len(graph.vertex_ids()) - 1):
            for u, v, weight in directed_edges:
                if dist[u] != INF and dist[u] + weight < dist[v]:
                    dist[v] = dist[u] + weight
        can_still_improve = any(
            dist[u] != INF and dist[u] + weight < dist[v]
            for u, v, weight in directed_edges
        )
        self.assertTrue(can_still_improve)

    def test_bellman_ford_path_weight(self) -> None:
        graph = make_delta_graph(with_negative_cycle=False)
        path = graph.bellman_ford_path("MAIN", "PARK")
        self.assertEqual(path[0], "MAIN")
        self.assertEqual(path[-1], "PARK")
        self.assertEqual(graph.path_weight(path), 3)


class TestFloydWarshall(unittest.TestCase):
    """Алгоритм Флойда-Уоршелла и перекрёстная проверка с Дейкстрой."""

    def setUp(self) -> None:
        self.graph = make_campus_graph()

    def test_matches_dijkstra_from_every_vertex(self) -> None:
        dist, _ = self.graph.floyd_warshall()
        for source in self.graph.vertex_ids():
            dijkstra_dist, _ = self.graph.dijkstra(source)
            for target in self.graph.vertex_ids():
                self.assertEqual(
                    dist[source][target],
                    dijkstra_dist[target],
                    f"расхождение для пары {source} -> {target}",
                )

    def test_distance_matrix_is_symmetric(self) -> None:
        dist, _ = self.graph.floyd_warshall()
        for u in self.graph.vertex_ids():
            for v in self.graph.vertex_ids():
                self.assertEqual(dist[u][v], dist[v][u])

    def test_diagonal_is_zero(self) -> None:
        dist, _ = self.graph.floyd_warshall()
        for vid in self.graph.vertex_ids():
            self.assertEqual(dist[vid][vid], 0)

    def test_path_reconstruction_sum_equals_distance(self) -> None:
        dist, _ = self.graph.floyd_warshall()
        for source in self.graph.vertex_ids():
            for target in self.graph.vertex_ids():
                if source == target:
                    continue
                path = self.graph.floyd_warshall_path(source, target)
                self.assertEqual(path[0], source)
                self.assertEqual(path[-1], target)
                self.assertEqual(
                    self.graph.path_weight(path),
                    dist[source][target],
                    f"путь {source} -> {target} не согласован с расстоянием",
                )

    def test_predecessor_matrix_links_path(self) -> None:
        dist, pred = self.graph.floyd_warshall()
        source, target = "MAIN", "DORM"
        self.assertEqual(dist[source][target], 12)
        self.assertEqual(pred[source][target], "PARK")
        self.assertEqual(pred[source]["PARK"], "MAIN")

    def test_all_pairs_paths_cover_every_pair(self) -> None:
        paths = self.graph.all_pairs_paths()
        self.assertEqual(len(paths), 10)
        for source, row in paths.items():
            self.assertEqual(len(row), 10)
            for target, path in row.items():
                if source == target:
                    self.assertEqual(path, [source])
                else:
                    self.assertTrue(path)
                    self.assertEqual(path[0], source)
                    self.assertEqual(path[-1], target)

    def test_eccentricity_and_diameter(self) -> None:
        ecc = self.graph.eccentricity()
        dist, _ = self.graph.floyd_warshall()
        for vid in self.graph.vertex_ids():
            expected = max(value for value in dist[vid].values() if value != INF)
            self.assertEqual(ecc[vid], expected)
        self.assertEqual(self.graph.diameter(), max(ecc.values()))
        self.assertEqual(self.graph.diameter(), 16)

    def test_shortest_paths_in_dag_match_floyd(self) -> None:
        dag = make_campus_dag()
        dag_dist, _ = dag.shortest_paths_dag("PARK")
        floyd_dist, _ = dag.floyd_warshall()
        for vid in dag.vertex_ids():
            self.assertEqual(dag_dist[vid], floyd_dist["PARK"][vid])


class TestMinimumSpanningTree(unittest.TestCase):
    """Краскал и Прим должны давать остов минимального веса."""

    def setUp(self) -> None:
        self.graph = make_campus_graph()

    def test_kruskal_and_prim_weights_are_equal(self) -> None:
        kruskal_weight, _ = self.graph.kruskal_mst()
        prim_weight, _ = self.graph.prim_mst("MAIN")
        self.assertEqual(kruskal_weight, prim_weight)

    def test_mst_weight_matches_reference_implementation(self) -> None:
        kruskal_weight, _ = self.graph.kruskal_mst()
        prim_weight, _ = self.graph.prim_mst("LIB")
        reference = reference_prim_weight(self.graph)
        self.assertEqual(kruskal_weight, reference)
        self.assertEqual(prim_weight, reference)
        self.assertEqual(kruskal_weight, 40)

    def test_mst_has_correct_number_of_edges(self) -> None:
        _, kruskal_edges = self.graph.kruskal_mst()
        _, prim_edges = self.graph.prim_mst("MAIN")
        self.assertEqual(len(kruskal_edges), len(self.graph.vertices) - 1)
        self.assertEqual(len(prim_edges), len(self.graph.vertices) - 1)

    def test_mst_is_a_spanning_tree(self) -> None:
        _, edges = self.graph.kruskal_mst()
        dsu = DSU(self.graph.vertices)
        for edge in edges:
            self.assertTrue(dsu.union(edge.u, edge.v), "остов содержит цикл")
        self.assertEqual(len({vid for edge in edges for vid in (edge.u, edge.v)}), 10)

    def test_mst_edges_are_taken_in_ascending_weight(self) -> None:
        _, edges = self.graph.kruskal_mst()
        weights = [edge.weight for edge in edges]
        self.assertEqual(weights, sorted(weights))

    def test_dsu_behaviour(self) -> None:
        dsu = DSU(["A", "B", "C"])
        self.assertTrue(dsu.union("A", "B"))
        self.assertFalse(dsu.union("A", "B"))
        self.assertEqual(dsu.find("A"), dsu.find("B"))
        self.assertNotEqual(dsu.find("A"), dsu.find("C"))
        self.assertTrue(dsu.union("B", "C"))
        self.assertEqual(dsu.find("A"), dsu.find("C"))


class TestTopologicalSort(unittest.TestCase):
    """Топологическая сортировка алгоритмом Кана."""

    def test_sort_on_dag(self) -> None:
        dag = make_campus_dag()
        order = dag.topological_sort()
        self.assertEqual(len(order), len(dag.vertex_ids()))
        position = {vid: index for index, vid in enumerate(order)}
        for edge in dag.edges:
            self.assertLess(position[edge.u], position[edge.v], f"ребро {edge}")

    def test_sort_on_simple_dag(self) -> None:
        graph = Graph(
            vertices=[Vertex("A", "A"), Vertex("B", "B"), Vertex("C", "C")],
            directed=True,
        )
        graph.add_edge("A", "B", 1)
        graph.add_edge("A", "C", 1)
        graph.add_edge("B", "C", 1)
        order = graph.topological_sort()
        self.assertEqual(order, ["A", "B", "C"])

    def test_cycle_is_detected(self) -> None:
        graph = Graph(
            vertices=[Vertex("A", "A"), Vertex("B", "B"), Vertex("C", "C")],
            directed=True,
        )
        graph.add_edge("A", "B", 1)
        graph.add_edge("B", "C", 1)
        graph.add_edge("C", "A", 1)
        with self.assertRaises(CycleError):
            graph.topological_sort()

    def test_topological_sort_requires_directed_graph(self) -> None:
        graph = make_campus_graph()
        with self.assertRaises(ValueError):
            graph.topological_sort()


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestTaskGraph(unittest.TestCase):
    """Проверки исходного графа из технического задания.

    Исходные данные: 7 вершин (A-G) и 13 ориентированных рёбер,
    которые добавляются строго в указанном в задании порядке.
    Контрольные значения взяты из самого задания.
    """

    def setUp(self) -> None:
        self.graph = make_task_graph()

    # ---------- этап 1: основные понятия ----------

    def test_vertex_and_edge_counts(self) -> None:
        """В графе 7 вершин и 13 рёбер."""
        self.assertEqual(self.graph.vertex_count(), 7)
        self.assertEqual(self.graph.edge_count(), 13)

    def test_graph_is_directed_and_weighted(self) -> None:
        """Граф ориентированный и взвешенный."""
        self.assertTrue(self.graph.directed)
        self.assertTrue(all(isinstance(e.weight, int) for e in self.graph.edges))

    def test_no_loops(self) -> None:
        """Петель в графе нет."""
        self.assertFalse(has_loops(self.graph))

    def test_no_multiple_edges(self) -> None:
        """Кратных рёбер нет; B -> D и D -> B - разные ориентированные рёбра."""
        self.assertFalse(has_multiple_edges(self.graph))

    def test_has_cycle(self) -> None:
        """В графе есть циклы."""
        self.assertTrue(has_cycle(self.graph))

    def test_weakly_connected(self) -> None:
        """Граф слабосвязный."""
        self.assertTrue(is_weakly_connected(self.graph))

    def test_not_strongly_connected(self) -> None:
        """Граф не является сильносвязным."""
        self.assertFalse(is_strongly_connected(self.graph))

    # ---------- этап 2: операции класса ----------

    def test_duplicate_edge_rejected(self) -> None:
        """Повторное добавление того же ребра запрещено."""
        with self.assertRaises(ValueError):
            self.graph.add_edge("A", "B", 3)

    def test_loop_rejected(self) -> None:
        """Петля запрещена."""
        with self.assertRaises(ValueError):
            self.graph.add_edge("A", "A", 1)

    def test_edge_from_unknown_vertex_rejected(self) -> None:
        """Ребро из отсутствующей вершины запрещено."""
        with self.assertRaises(KeyError):
            self.graph.add_edge("X", "B", 1)

    def test_remove_and_restore_edge(self) -> None:
        """После удаления A -> E рёбер 12, после возврата - снова 13."""
        self.assertTrue(self.graph.remove_edge("A", "E"))
        self.assertEqual(self.graph.edge_count(), 12)
        self.assertFalse(self.graph.has_edge("A", "E"))
        self.graph.add_edge("A", "E", 15)
        self.assertEqual(self.graph.edge_count(), 13)
        self.assertTrue(self.graph.has_edge("A", "E"))

    def test_remove_vertex(self) -> None:
        """Удаление вершины убирает её и все её рёбра."""
        self.assertTrue(self.graph.remove_vertex("G"))
        self.assertEqual(self.graph.vertex_count(), 6)
        self.assertEqual(self.graph.edge_count(), 12)
        self.assertFalse(self.graph.has_edge("G", "F"))

    def test_edges_are_directed(self) -> None:
        """Добавление A -> B не создаёт B -> A."""
        self.assertTrue(self.graph.has_edge("A", "B"))
        self.assertFalse(self.graph.has_edge("B", "A"))

    # ---------- этап 3: представления ----------

    def test_adjacency_list_matches_task(self) -> None:
        """Список смежности совпадает с контрольным из задания."""
        expected = {
            "A": [("B", 3), ("C", 8), ("E", 15)],
            "B": [("C", 2), ("D", 5)],
            "C": [("D", 1), ("E", 7)],
            "D": [("B", 4), ("E", 2), ("F", 6)],
            "E": [("F", 1)],
            "F": [("C", 3)],
            "G": [("F", 2)],
        }
        self.assertEqual(to_adjacency_list(self.graph), expected)

    def test_adjacency_matrix_matches_task(self) -> None:
        """Матрица смежности совпадает с контрольной из задания."""
        order = ["A", "B", "C", "D", "E", "F", "G"]
        expected = {
            "A": [0, 1, 1, 0, 1, 0, 0],
            "B": [0, 0, 1, 1, 0, 0, 0],
            "C": [0, 0, 0, 1, 1, 0, 0],
            "D": [0, 1, 0, 0, 1, 1, 0],
            "E": [0, 0, 0, 0, 0, 1, 0],
            "F": [0, 0, 1, 0, 0, 0, 0],
            "G": [0, 0, 0, 0, 0, 1, 0],
        }
        matrix = to_adjacency_matrix(self.graph)
        for u in order:
            self.assertEqual([matrix[u][v] for v in order], expected[u], f"строка {u}")

    def test_weight_matrix_matches_task(self) -> None:
        """Начальная матрица весов совпадает с контрольной из задания."""
        order = ["A", "B", "C", "D", "E", "F", "G"]
        expected = {
            "A": [0, 3, 8, float("inf"), 15, float("inf"), float("inf")],
            "B": [float("inf"), 0, 2, 5, float("inf"), float("inf"), float("inf")],
            "C": [float("inf"), float("inf"), 0, 1, 7, float("inf"), float("inf")],
            "D": [float("inf"), 4, float("inf"), 0, 2, 6, float("inf")],
            "E": [float("inf"), float("inf"), float("inf"), float("inf"), 0, 1, float("inf")],
            "F": [float("inf"), float("inf"), 3, float("inf"), float("inf"), 0, float("inf")],
            "G": [float("inf"), float("inf"), float("inf"), float("inf"), float("inf"), 2, 0],
        }
        matrix = to_weight_matrix(self.graph)
        for u in order:
            self.assertEqual([matrix[u][v] for v in order], expected[u], f"строка {u}")

    def test_edge_list_matches_task(self) -> None:
        """Список рёбер содержит все 13 рёбер исходного набора."""
        edges = to_edge_list(self.graph)
        self.assertEqual(len(edges), 13)
        self.assertIn(("A", "B", 3), edges)
        self.assertIn(("G", "F", 2), edges)

    # ---------- этап 4: степени ----------

    def test_degrees_match_task(self) -> None:
        """Исходящие и входящие степени совпадают с контрольными."""
        expected = {
            "A": (3, 0),
            "B": (2, 2),
            "C": (2, 3),
            "D": (3, 2),
            "E": (1, 3),
            "F": (1, 3),
            "G": (1, 0),
        }
        for vid, (out_degree, in_degree) in expected.items():
            self.assertEqual(self.graph.out_degree(vid), out_degree, f"out {vid}")
            self.assertEqual(self.graph.in_degree(vid), in_degree, f"in {vid}")

    def test_degree_sums_equal_edge_count(self) -> None:
        """Сумма исходящих и сумма входящих степеней равны числу рёбер."""
        order = self.graph.vertex_ids()
        out_sum = sum(self.graph.out_degree(v) for v in order)
        in_sum = sum(self.graph.in_degree(v) for v in order)
        self.assertEqual(out_sum, 13)
        self.assertEqual(in_sum, 13)

    def test_sources_and_sinks(self) -> None:
        """Источники (входящая степень 0) - A и G, стоков в графе нет.

        Так терминология задания: у A и G нет входящих рёбер, поэтому
        маршрут в них не может прийти; стоков (исходящая степень 0)
        в графе нет.
        """
        order = self.graph.vertex_ids()
        sources = [v for v in order if self.graph.in_degree(v) == 0]
        sinks = [v for v in order if self.graph.out_degree(v) == 0]
        self.assertEqual(sources, ["A", "G"])
        self.assertEqual(sinks, [])

    # ---------- этап 5: маршруты, пути и циклы ----------

    def test_walk_a_b_c_d_e_f(self) -> None:
        """Маршрут A -> B -> C -> D -> E -> F: вес 9, пять рёбер."""
        vertices = ["A", "B", "C", "D", "E", "F"]
        self.assertTrue(is_valid_walk(self.graph, vertices))
        self.assertTrue(is_simple_path(vertices))
        self.assertFalse(is_cycle(self.graph, vertices))
        self.assertEqual(len(vertices) - 1, 5)
        self.assertEqual(walk_weight(self.graph, vertices), 9)

    def test_cycle_b_c_d_b(self) -> None:
        """Маршрут B -> C -> D -> B: цикл из трёх рёбер, вес 7."""
        vertices = ["B", "C", "D", "B"]
        self.assertTrue(is_valid_walk(self.graph, vertices))
        self.assertTrue(is_cycle(self.graph, vertices))
        self.assertEqual(len(vertices) - 1, 3)
        self.assertEqual(walk_weight(self.graph, vertices), 7)

    def test_walk_a_d_e_is_not_valid(self) -> None:
        """Маршрут A -> D -> E недопустим: ребра A -> D нет."""
        vertices = ["A", "D", "E"]
        self.assertFalse(is_valid_walk(self.graph, vertices))
        self.assertIsNone(walk_weight(self.graph, vertices))

    def test_walk_a_b_c_b_is_not_valid(self) -> None:
        """Маршрут A -> B -> C -> B недопустим: ребра C -> B нет."""
        vertices = ["A", "B", "C", "B"]
        self.assertFalse(is_valid_walk(self.graph, vertices))
        self.assertIsNone(walk_weight(self.graph, vertices))
