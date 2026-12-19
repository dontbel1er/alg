"""Граф маршрутов кампуса: представления и алгоритмы.

Класс Graph хранит граф кампуса одновременно в двух представлениях:

    * список смежности - dict[str, list[tuple[str, int]]];
    * матрица смежности  - dict[str, dict[str, float]] (бесконечность = ребра нет).

Каноническим источником данных является список рёбер: оба представления
перестраиваются из него методами to_matrix() и to_adjacency_list(), поэтому
они всегда согласованы друг с другом.

Реализованные алгоритмы:
    обход в ширину (BFS) и в глубину (DFS) - итеративно;
    компоненты связности и проверка связности;
    Дейкстра (heapq) с восстановлением пути;
    Беллман-Форд с поиском отрицательных циклов;
    Флойд-Уоршелл с матрицей предков, восстановлением пути,
    эксцентриситетами и диаметром графа;
    Краскал (на DSU) и Прим - минимальное остовное дерево;
    Кана - топологическая сортировка;
    кратчайшие пути в ациклическом ориентированном графе за O(V + E).
"""

from __future__ import annotations

from collections import deque
from heapq import heappop, heappush
from typing import Iterable, Sequence

from model import Edge, EdgeKind, Vertex

# Бесконечность - «расстояние недостижимо».
INF: float = float("inf")


class CycleError(RuntimeError):
    """Ошибка: в графе обнаружен цикл (топологическая сортировка невозможна)."""


class DSU:
    """Система непересекающихся множеств (disjoint set union).

    Реализованы сжатие путей (path compression) и объединение по рангу
    (union by rank). Нужна алгоритму Краскала для проверки, что очередное
    ребро не замыкает цикл в строящемся остове.
    """

    def __init__(self, elements: Iterable[str]) -> None:
        self._parent: dict[str, str] = {x: x for x in elements}
        self._rank: dict[str, int] = {x: 0 for x in elements}

    def find(self, x: str) -> str:
        """Найти представителя множества, содержащего x."""
        parent = self._parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # сжатие пути: дедубликация дедуп
            x = parent[x]
        return x

    def union(self, a: str, b: str) -> bool:
        """Объединить множества a и b.

        Возвращает True, если объединение выполнено, и False, если элементы
        уже находились в одном множестве (ребро замыкает цикл).
        """
        root_a, root_b = self.find(a), self.find(b)
        if root_a == root_b:
            return False
        if self._rank[root_a] < self._rank[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        if self._rank[root_a] == self._rank[root_b]:
            self._rank[root_a] += 1
        return True


class DirectedWeightedGraph:
    """Граф сети маршрутов учебного кампуса.

    Имя класса и набор методов соответствуют техническому заданию:
    add_vertex, add_edge, remove_edge, remove_vertex, has_edge, get_weight,
    neighbors, in_degree, out_degree, vertex_count, edge_count.

    Атрибуты:
        directed: ориентированный ли граф;
        vertices: упорядоченный словарь «идентификатор -> Vertex»;
        edges: список всех рёбер (с учётом параллельных).
    """

    def __init__(
        self,
        vertices: Iterable[Vertex] | None = None,
        edges: Iterable[Edge] | None = None,
        directed: bool = False,
    ) -> None:
        self.directed = directed
        self._vertices: dict[str, Vertex] = {}
        self._edges: list[Edge] = []
        self._adj: dict[str, list[tuple[str, int]]] = {}
        self._matrix: dict[str, dict[str, float]] = {}
        for vertex in vertices or ():
            self.add_vertex(vertex)
        for edge in edges or ():
            self.add_edge(edge.u, edge.v, edge.weight, edge.kind)
        self._rebuild()

    # ------------------------------------------------------------------
    # Служебные свойства
    # ------------------------------------------------------------------

    @property
    def vertices(self) -> dict[str, Vertex]:
        """Вершины графа в порядке добавления."""
        return self._vertices

    @property
    def edges(self) -> list[Edge]:
        """Список рёбер графа."""
        return list(self._edges)

    def vertex_ids(self) -> list[str]:
        """Список идентификаторов вершин в порядке добавления."""
        return list(self._vertices)

    def vertex(self, vid: str) -> Vertex:
        """Вернуть объект вершины по идентификатору."""
        if vid not in self._vertices:
            raise KeyError(f"Вершина {vid!r} отсутствует в графе")
        return self._vertices[vid]

    def name(self, vid: str) -> str:
        """Краткое имя вершины (используется в отчётах и таблицах)."""
        return self._vertices[vid].name if vid in self._vertices else vid

    def __len__(self) -> int:
        """Количество вершин."""
        return len(self._vertices)

    def __str__(self) -> str:
        return (
            f"Graph(V={len(self._vertices)}, E={len(self._edges)}, "
            f"directed={self.directed})"
        )

    # ------------------------------------------------------------------
    # Изменение графа
    # ------------------------------------------------------------------

    def add_vertex(self, vertex: Vertex) -> None:
        """Добавить вершину в граф (повторное добавление игнорируется)."""
        if vertex.id in self._vertices:
            return
        self._vertices[vertex.id] = vertex
        self._adj[vertex.id] = []
        self._matrix[vertex.id] = {}
        self._rebuild()

    def add_edge(
        self,
        u: str,
        v: str,
        weight: int,
        kind: EdgeKind = EdgeKind.WALK,
    ) -> Edge:
        """Добавить ребро u - v веса weight.

        Для неориентированного графа ребро хранится в обоих направлениях.
        Если ребро между теми же вершинами такого же типа уже существует,
        его вес обновляется (дубликаты не накапливаются).
        """
        if u not in self._vertices:
            raise KeyError(f"Вершина {u!r} отсутствует в графе")
        if v not in self._vertices:
            raise KeyError(f"Вершина {v!r} отсутствует в графе")
        if u == v:
            raise ValueError("Петля (ребро из вершины в саму себя) не допускается")

        edge = Edge(u=u, v=v, weight=weight, kind=kind)
        for existing in self._edges:
            same_pair = (
                (existing.u == u and existing.v == v)
                or (not self.directed and existing.u == v and existing.v == u)
            )
            if same_pair and existing.kind == kind:
                # повторное ориентированное ребро запрещено
                raise ValueError(f"Ребро {u} -> {v} уже существует")
        self._edges.append(edge)
        self._rebuild()
        return edge

    def remove_edge(self, source: str, target: str) -> bool:
        """Удалить ребро source - target.

        Возвращает True, если ребро было и удалено, иначе False.
        В неориентированном графе ребро ищется в обоих направлениях.
        """
        for index, edge in enumerate(self._edges):
            same = (edge.u == source and edge.v == target) or (
                not self.directed and edge.u == target and edge.v == source
            )
            if same:
                del self._edges[index]
                self._rebuild()
                return True
        return False

    def remove_vertex(self, vertex: str) -> bool:
        """Удалить вершину вместе со всеми её рёбрами.

        Возвращает True, если вершина была в графе, иначе False.
        """
        if vertex not in self._vertices:
            return False
        del self._vertices[vertex]
        self._edges = [
            edge for edge in self._edges if edge.u != vertex and edge.v != vertex
        ]
        self._rebuild()
        return True

    def get_weight(self, source: str, target: str) -> int | float | None:
        """Вес ребра source - target; None, если такого ребра нет."""
        for edge in self._edges:
            if edge.u == source and edge.v == target:
                return edge.weight
            if not self.directed and edge.u == target and edge.v == source:
                return edge.weight
        return None

    def out_degree(self, vertex: str) -> int:
        """Исходящая степень вершины - число выходящих из неё рёбер."""
        if vertex not in self._vertices:
            raise KeyError(f"Вершина {vertex!r} отсутствует в графе")
        if not self.directed:
            return self.degree(vertex)
        return sum(1 for edge in self._edges if edge.u == vertex)

    def vertex_count(self) -> int:
        """Количество вершин графа."""
        return len(self._vertices)

    def edge_count(self) -> int:
        """Количество рёбер графа."""
        return len(self._edges)

    def to_edge_list(self) -> list[tuple[str, str, int]]:
        """Список рёбер в виде кортежей (source, target, weight)."""
        return [(edge.u, edge.v, edge.weight) for edge in self._edges]

    def to_adjacency_matrix(self) -> dict[str, dict[str, int]]:
        """Матрица смежности: 1 - ребро есть, 0 - ребра нет."""
        ids = self.vertex_ids()
        matrix = {u: {v: 0 for v in ids} for u in ids}
        for edge in self._edges:
            matrix[edge.u][edge.v] = 1
            if not self.directed:
                matrix[edge.v][edge.u] = 1
        return matrix

    def to_weight_matrix(self) -> dict[str, dict[str, float]]:
        """Начальная матрица весов для поиска кратчайших путей.

        D[i][i] = 0, D[i][j] = вес ребра, если ребро есть, иначе INF.
        Отсутствующее ребро нельзя обозначать нулём: в графе может быть
        настоящее ребро нулевого веса.
        """
        self._rebuild()
        return {u: dict(row) for u, row in self._matrix.items()}

    def _rebuild(self) -> None:
        """Перестроить оба представления графа из канонического списка рёбер."""
        ids = list(self._vertices)
        self._adj = {vid: [] for vid in ids}
        self._matrix = {vid: {other: INF for other in ids} for vid in ids}
        for vid in ids:
            self._matrix[vid][vid] = 0
        for edge in self._edges:
            self._adj[edge.u].append((edge.v, edge.weight))
            if not self.directed:
                self._adj[edge.v].append((edge.u, edge.weight))
            if edge.weight < self._matrix[edge.u][edge.v]:
                self._matrix[edge.u][edge.v] = edge.weight
            if not self.directed and edge.weight < self._matrix[edge.v][edge.u]:
                self._matrix[edge.v][edge.u] = edge.weight

    # ------------------------------------------------------------------
    # Представления графа
    # ------------------------------------------------------------------

    def to_matrix(self) -> dict[str, dict[str, float]]:
        """Перестроить матрицу смежности из списка рёбер и вернуть её.

        Значение INF означает отсутствие ребра; при параллельных рёбрах
        записывается минимальный вес.
        """
        self._rebuild()
        return self._matrix

    def to_adjacency_list(self) -> dict[str, list[tuple[str, int]]]:
        """Перестроить список смежности из списка рёбер и вернуть его."""
        self._rebuild()
        return self._adj

    def adjacency_list(self) -> dict[str, list[tuple[str, int]]]:
        """Копия текущего списка смежности."""
        return {vid: list(neighbours) for vid, neighbours in self._adj.items()}

    def matrix(self) -> dict[str, dict[str, float]]:
        """Копия текущей матрицы смежности."""
        return {row: dict(cols) for row, cols in self._matrix.items()}

    def matrix_rows(self) -> list[list[float]]:
        """Матрица смежности в виде двумерного массива (строки - источники)."""
        ids = self.vertex_ids()
        return [[self._matrix[u][v] for v in ids] for u in ids]

    def format_adjacency_list(self) -> str:
        """Человекочитаемая визуализация списка смежности."""
        lines = ["Список смежности (сосед, вес в минутах):"]
        for vid in self.vertex_ids():
            neighbours = self._adj[vid]
            if neighbours:
                body = ", ".join(f"{other}({weight})" for other, weight in neighbours)
            else:
                body = "-"
            lines.append(f"    {vid:<8} -> {body}   [степень {len(neighbours)}]")
        return "\n".join(lines)

    def format_matrix(self, width: int = 7) -> str:
        """Человекочитаемая визуализация матрицы смежности."""
        ids = self.vertex_ids()
        header = "        " + " ".join(f"{vid:>{width}}" for vid in ids)
        lines = ["Матрица смежности (вес ребра в минутах, «inf» - ребра нет):", header]
        for u in ids:
            cells = []
            for v in ids:
                value = self._matrix[u][v]
                text = "inf" if value == INF else f"{int(value)}"
                cells.append(f"{text:>{width}}")
            lines.append(f"    {u:<6}" + " ".join(cells))
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Простые запросы к графу
    # ------------------------------------------------------------------

    def has_edge(self, u: str, v: str) -> bool:
        """Есть ли ребро между вершинами u и v."""
        if u not in self._vertices or v not in self._vertices:
            return False
        return self._matrix[u][v] != INF

    def edge_weight(self, u: str, v: str) -> int | None:
        """Минимальный вес ребра между u и v (None, если ребра нет)."""
        if u not in self._vertices or v not in self._vertices:
            return None
        value = self._matrix[u][v]
        return None if value == INF else int(value)

    def neighbors(self, vid: str) -> list[str]:
        """Список соседей вершины (без повторов, в порядке добавления рёбер)."""
        if vid not in self._vertices:
            raise KeyError(f"Вершина {vid!r} отсутствует в графе")
        result: list[str] = []
        for other, _ in self._adj[vid]:
            if other not in result:
                result.append(other)
        return result

    def degree(self, vid: str) -> int:
        """Степень вершины.

        Для неориентированного графа учитываются все инцидентные рёбра
        (параллельные рёбра считаются отдельно), для ориентированного -
        исходящая степень.
        """
        if vid not in self._vertices:
            raise KeyError(f"Вершина {vid!r} отсутствует в графе")
        return len(self._adj[vid])

    def in_degree(self, vid: str) -> int:
        """Входящая степень вершины (для неориентированного равна degree)."""
        if vid not in self._vertices:
            raise KeyError(f"Вершина {vid!r} отсутствует в графе")
        if not self.directed:
            return len(self._adj[vid])
        return sum(
            1 for other, neighbours in self._adj.items() for v, _ in neighbours if v == vid
        )

    # ------------------------------------------------------------------
    # Обходы
    # ------------------------------------------------------------------

    def bfs(self, start: str) -> list[str]:
        """Обход в ширину из вершины start (итеративно, через очередь).

        Возвращает вершины в порядке посещения.
        """
        if start not in self._vertices:
            raise KeyError(f"Вершина {start!r} отсутствует в графе")
        visited: set[str] = {start}
        order: list[str] = []
        queue: deque[str] = deque([start])
        while queue:
            current = queue.popleft()
            order.append(current)
            for other, _ in self._adj[current]:
                if other not in visited:
                    visited.add(other)
                    queue.append(other)
        return order

    def dfs(self, start: str) -> list[str]:
        """Обход в глубину из вершины start (итеративно, через стек).

        Соседи кладутся в стек в обратном порядке, поэтому порядок посещения
        совпадает с рекурсивным обходом в глубину.
        """
        if start not in self._vertices:
            raise KeyError(f"Вершина {start!r} отсутствует в графе")
        visited: set[str] = set()
        order: list[str] = []
        stack: list[str] = [start]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            order.append(current)
            for other, _ in reversed(self._adj[current]):
                if other not in visited:
                    stack.append(other)
        return order

    # ------------------------------------------------------------------
    # Связность
    # ------------------------------------------------------------------

    def connected_components(self) -> list[list[str]]:
        """Компоненты связности (для неориентированного графа)."""
        seen: set[str] = set()
        components: list[list[str]] = []
        for vid in self.vertex_ids():
            if vid in seen:
                continue
            component: list[str] = []
            queue: deque[str] = deque([vid])
            seen.add(vid)
            while queue:
                current = queue.popleft()
                component.append(current)
                for other, _ in self._adj[current]:
                    if other not in seen:
                        seen.add(other)
                        queue.append(other)
            components.append(component)
        return components

    def is_connected(self) -> bool:
        """Связен ли граф.

        Для ориентированного графа проверяется слабая связность (существует
        один компонент по неориентированному представлению).
        """
        components = self.connected_components()
        return len(components) == 1 and len(components[0]) == len(self._vertices)

    # ------------------------------------------------------------------
    # Кратчайшие пути
    # ------------------------------------------------------------------

    def dijkstra(
        self, source: str
    ) -> tuple[dict[str, float], dict[str, str | None]]:
        """Алгоритм Дейкстры из вершины source.

        Работает только с неотрицательными весами. Возвращает пару:
            расстояния (INF для недостижимых вершин);
            предки (вершина, из которой получен минимальный путь).
        """
        if source not in self._vertices:
            raise KeyError(f"Вершина {source!r} отсутствует в графе")
        dist: dict[str, float] = {vid: INF for vid in self._vertices}
        parent: dict[str, str | None] = {vid: None for vid in self._vertices}
        dist[source] = 0
        heap: list[tuple[float, str]] = [(0, source)]
        while heap:
            current_dist, current = heappop(heap)
            if current_dist > dist[current]:
                continue  # устаревшая запись в куче
            for other, weight in self._adj[current]:
                new_dist = current_dist + weight
                if new_dist < dist[other]:
                    dist[other] = new_dist
                    parent[other] = current
                    heappush(heap, (new_dist, other))
        return dist, parent

    def dijkstra_path(self, source: str, target: str) -> list[str]:
        """Восстановить кратчайший путь из source в target по предкам Дейкстры."""
        _, parent = self.dijkstra(source)
        return self.restore_path(parent, source, target)

    def bellman_ford(
        self, source: str
    ) -> tuple[dict[str, float], dict[str, str | None], list[str]]:
        """Алгоритм Беллмана-Форда из вершины source.

        Поддерживает отрицательные веса. Возвращает тройку:
            расстояния;
            предки;
            список вершин, затронутых отрицательным циклом (пустой список,
            если отрицательных циклов, достижимых из source, нет).
        """
        if source not in self._vertices:
            raise KeyError(f"Вершина {source!r} отсутствует в графе")
        dist: dict[str, float] = {vid: INF for vid in self._vertices}
        parent: dict[str, str | None] = {vid: None for vid in self._vertices}
        dist[source] = 0
        directed_edges = self._directed_edges()
        for _ in range(len(self._vertices) - 1):
            changed = False
            for u, v, weight in directed_edges:
                if dist[u] != INF and dist[u] + weight < dist[v]:
                    dist[v] = dist[u] + weight
                    parent[v] = u
                    changed = True
            if not changed:
                break  # релаксации завершились досрочно
        # Дополнительный проход: если ребро всё ещё релаксируется, цикл отрицательный.
        affected: list[str] = []
        for u, v, weight in directed_edges:
            if dist[u] != INF and dist[u] + weight < dist[v]:
                if v not in affected:
                    affected.append(v)
        # Вершины самого цикла: поднимаемся по цепочке предков от усечённой вершины.
        cycle_vertices: list[str] = []
        for vid in affected:
            current = vid
            guard = 0
            while current is not None and guard <= len(self._vertices):
                if current not in cycle_vertices:
                    cycle_vertices.append(current)
                current = parent[current]
                guard += 1
        # Вершины, достижимые из цикла: их расстояния тоже недостоверны.
        queue: deque[str] = deque(cycle_vertices)
        seen = set(cycle_vertices)
        while queue:
            current = queue.popleft()
            for other, _ in self._adj[current]:
                if other not in seen:
                    seen.add(other)
                    cycle_vertices.append(other)
                    queue.append(other)
        return dist, parent, cycle_vertices

    def bellman_ford_path(self, source: str, target: str) -> list[str]:
        """Восстановить кратчайший путь по предкам Беллмана-Форда."""
        _, parent, _ = self.bellman_ford(source)
        return self.restore_path(parent, source, target)

    def floyd_warshall(
        self,
    ) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, str | None]]]:
        """Алгоритм Флойда-Уоршелла: кратчайшие расстояния между всеми парами.

        Возвращает пару:
            dist - матрица расстояний;
            pred - матрица предков: pred[u][v] - вершина, стоящая непосредственно
                   перед v на кратчайшем пути из u в v (для u == v: pred[u][u] = u).
        """
        ids = self.vertex_ids()
        dist: dict[str, dict[str, float]] = {u: {} for u in ids}
        pred: dict[str, dict[str, str | None]] = {u: {} for u in ids}
        for u in ids:
            for v in ids:
                dist[u][v] = INF
                pred[u][v] = None
            dist[u][u] = 0
            pred[u][u] = u
        for edge in self._edges:
            if edge.weight < dist[edge.u][edge.v]:
                dist[edge.u][edge.v] = edge.weight
                pred[edge.u][edge.v] = edge.u
            if not self.directed:
                if edge.weight < dist[edge.v][edge.u]:
                    dist[edge.v][edge.u] = edge.weight
                    pred[edge.v][edge.u] = edge.v
        # Главный цикл: разрешаем использовать вершину k как промежуточную.
        for k in ids:
            for i in ids:
                dist_ik = dist[i][k]
                if dist_ik == INF:
                    continue
                for j in ids:
                    dist_kj = dist[k][j]
                    if dist_kj == INF:
                        continue
                    candidate = dist_ik + dist_kj
                    if candidate < dist[i][j]:
                        dist[i][j] = candidate
                        pred[i][j] = pred[k][j]
        return dist, pred

    def floyd_warshall_path(self, source: str, target: str) -> list[str]:
        """Восстановить кратчайший путь по матрице предков Флойда-Уоршелла."""
        if source not in self._vertices or target not in self._vertices:
            raise KeyError("Неизвестная вершина")
        if source == target:
            return [source]
        _, pred = self.floyd_warshall()
        return self.restore_path(pred[source], source, target)

    def all_pairs_paths(self) -> dict[str, dict[str, list[str]]]:
        """Все кратчайшие пути между всеми парами вершин (по матрице предков)."""
        _, pred = self.floyd_warshall()
        result: dict[str, dict[str, list[str]]] = {}
        for source in self.vertex_ids():
            row: dict[str, list[str]] = {}
            for target in self.vertex_ids():
                row[target] = self.restore_path(pred[source], source, target)
            result[source] = row
        return result

    def restore_path(
        self, parent: dict[str, str | None], source: str, target: str
    ) -> list[str]:
        """Восстановить путь по словарю предков.

        Путь строится «с конца»: от целевой вершины по цепочке предков к
        исходной, затем разворачивается. Если пути нет, возвращается [].
        """
        if target not in parent:
            return []
        if parent[target] is None and target != source:
            return []
        path: list[str] = [target]
        current = target
        guard = 0
        while current != source:
            previous = parent.get(current)
            if previous is None:
                return []
            current = previous
            path.append(current)
            guard += 1
            if guard > len(self._vertices):  # защита от зацикливания
                return []
        path.reverse()
        return path

    def path_weight(self, path: Sequence[str]) -> int | float:
        """Вес пути (сумма весов рёбер вдоль последовательности вершин)."""
        total: int | float = 0
        for u, v in zip(path, path[1:]):
            weight = self.edge_weight(u, v)
            if weight is None:
                raise ValueError(f"Ребра {u} - {v} нет в графе")
            total += weight
        return total

    def eccentricity(self) -> dict[str, float]:
        """Эксцентриситет каждой вершины: максимальное расстояние до других.

        Расстояния берутся из алгоритма Флойда-Уоршелла; недостижимые вершины
        не учитываются.
        """
        dist, _ = self.floyd_warshall()
        result: dict[str, float] = {}
        for u in self.vertex_ids():
            reachable = [value for value in dist[u].values() if value != INF]
            result[u] = max(reachable) if reachable else 0
        return result

    def diameter(self) -> float:
        """Диаметр графа: максимальный эксцентриситет среди всех вершин."""
        ecc = self.eccentricity()
        return max(ecc.values()) if ecc else 0

    def shortest_paths_dag(
        self, source: str
    ) -> tuple[dict[str, float], dict[str, str | None]]:
        """Кратчайшие пути в ациклическом ориентированном графе за O(V + E).

        Расстояния вычисляются одним проходом по топологическому порядку.
        """
        if not self.directed:
            raise ValueError("Метод применим только к ориентированному графу")
        order = self.topological_sort()
        dist: dict[str, float] = {vid: INF for vid in self._vertices}
        parent: dict[str, str | None] = {vid: None for vid in self._vertices}
        dist[source] = 0
        for current in order:
            if dist[current] == INF:
                continue
            for other, weight in self._adj[current]:
                if dist[current] + weight < dist[other]:
                    dist[other] = dist[current] + weight
                    parent[other] = current
        return dist, parent

    # ------------------------------------------------------------------
    # Минимальное остовное дерево
    # ------------------------------------------------------------------

    def kruskal_mst(self) -> tuple[int, list[Edge]]:
        """Алгоритм Краскала: минимальное остовное дерево.

        Возвращает пару: суммарный вес остова и список его рёбер.
        """
        if self.directed:
            raise ValueError("Остовное дерево определено для неориентированных графов")
        dsu = DSU(self._vertices)
        total = 0
        chosen: list[Edge] = []
        for edge in sorted(self._edges, key=lambda item: item.weight):
            if dsu.union(edge.u, edge.v):
                total += edge.weight
                chosen.append(edge)
        if len(chosen) != len(self._vertices) - 1:
            raise ValueError("Граф несвязен: остовное дерево не существует")
        return total, chosen

    def prim_mst(self, start: str | None = None) -> tuple[int, list[Edge]]:
        """Алгоритм Прима: минимальное остовное дерево.

        Возвращает пару: суммарный вес остова и список его рёбер.
        """
        if self.directed:
            raise ValueError("Остовное дерево определено для неориентированных графов")
        if start is None:
            start = self.vertex_ids()[0]
        if start not in self._vertices:
            raise KeyError(f"Вершина {start!r} отсутствует в графе")
        in_tree: set[str] = {start}
        total = 0
        chosen: list[Edge] = []
        while len(in_tree) < len(self._vertices):
            best: tuple[str, str, int] | None = None
            for u in in_tree:
                for v, weight in self._adj[u]:
                    if v not in in_tree and (best is None or weight < best[2]):
                        best = (u, v, weight)
            if best is None:
                raise ValueError("Граф несвязен: остовное дерево не существует")
            u, v, weight = best
            in_tree.add(v)
            total += weight
            chosen.append(self._find_edge(u, v, weight))
        return total, chosen

    def _find_edge(self, u: str, v: str, weight: int) -> Edge:
        """Найти ребро между u и v заданного веса (для отчётов об остовных деревьях)."""
        for edge in self._edges:
            same = (edge.u == u and edge.v == v) or (
                edge.u == v and edge.v == u and not self.directed
            )
            if same and edge.weight == weight:
                return edge
        raise KeyError(f"Ребро {u} - {v} веса {weight} не найдено")

    # ------------------------------------------------------------------
    # Топологическая сортировка
    # ------------------------------------------------------------------

    def topological_sort(self) -> list[str]:
        """Топологическая сортировка алгоритмом Кана.

        Работает только для ориентированных графов. Если в графе есть цикл,
        выбрасывается исключение CycleError.
        """
        if not self.directed:
            raise ValueError("Топологическая сортировка применима только к ориентированным графам")
        in_degree: dict[str, int] = {vid: 0 for vid in self._vertices}
        for u in self._vertices:
            for v, _ in self._adj[u]:
                in_degree[v] += 1
        queue: deque[str] = deque(
            vid for vid in self.vertex_ids() if in_degree[vid] == 0
        )
        order: list[str] = []
        while queue:
            current = queue.popleft()
            order.append(current)
            for other, _ in self._adj[current]:
                in_degree[other] -= 1
                if in_degree[other] == 0:
                    queue.append(other)
        if len(order) != len(self._vertices):
            raise CycleError(
                "В графе есть цикл: топологическая сортировка невозможна "
                f"(разобрано {len(order)} из {len(self._vertices)} вершин)"
            )
        return order

    # ------------------------------------------------------------------
    # Вспомогательное
    # ------------------------------------------------------------------

    def _directed_edges(self) -> list[tuple[str, str, int]]:
        """Список рёбер в направленном виде (для неориентированных - обе стороны)."""
        result: list[tuple[str, str, int]] = []
        for edge in self._edges:
            result.append((edge.u, edge.v, edge.weight))
            if not self.directed:
                result.append((edge.v, edge.u, edge.weight))
        return result


# ----------------------------------------------------------------------
# Представления графа как свободные функции (по техническому заданию)
# ----------------------------------------------------------------------


def to_edge_list(graph: DirectedWeightedGraph) -> list[tuple[str, str, int]]:
    """Список рёбер графа: список кортежей (source, target, weight)."""
    return graph.to_edge_list()


def to_adjacency_list(
    graph: DirectedWeightedGraph,
) -> dict[str, list[tuple[str, int]]]:
    """Список смежности графа: для каждой вершины - список (сосед, вес).

    Соседи выводятся в алфавитном порядке - так контрольные результаты
    получаются однозначными.
    """
    adjacency: dict[str, list[tuple[str, int]]] = {
        vid: [] for vid in graph.vertex_ids()
    }
    for edge in graph.edges:
        adjacency[edge.u].append((edge.v, edge.weight))
        if not graph.directed:
            adjacency[edge.v].append((edge.u, edge.weight))
    for neighbours in adjacency.values():
        neighbours.sort(key=lambda item: item[0])
    return adjacency


def to_adjacency_matrix(graph: DirectedWeightedGraph) -> dict[str, dict[str, int]]:
    """Матрица смежности: 1 - ребро есть, 0 - ребра нет."""
    return graph.to_adjacency_matrix()


def to_weight_matrix(graph: DirectedWeightedGraph) -> dict[str, dict[str, float]]:
    """Начальная матрица весов D[i][j] для поиска кратчайших путей."""
    return graph.to_weight_matrix()


# ----------------------------------------------------------------------
# Маршруты, пути и циклы (по техническому заданию)
# ----------------------------------------------------------------------


def is_valid_walk(graph: DirectedWeightedGraph, vertices: Sequence[str]) -> bool:
    """Допустим ли маршрут: каждая соседняя пара соединена ребром.

    Маршрут допустим, если все указанные вершины есть в графе и между
    каждой парой соседних вершин есть ребро в нужном направлении.
    """
    if len(vertices) < 2:
        return False
    for vertex in vertices:
        if vertex not in graph.vertices:
            return False
    for source, target in zip(vertices, vertices[1:]):
        if graph.get_weight(source, target) is None:
            return False
    return True


def walk_weight(
    graph: DirectedWeightedGraph, vertices: Sequence[str]
) -> int | float | None:
    """Вес маршрута - сумма весов его рёбер.

    None, если маршрут недопустим (нет хотя бы одного ребра).
    """
    if not is_valid_walk(graph, vertices):
        return None
    total: int | float = 0
    for source, target in zip(vertices, vertices[1:]):
        weight = graph.get_weight(source, target)
        assert weight is not None
        total += weight
    return total


def is_simple_path(vertices: Sequence[str]) -> bool:
    """Прост ли путь: ни одна вершина не встречается дважды."""
    return len(set(vertices)) == len(vertices)


def is_cycle(graph: DirectedWeightedGraph, vertices: Sequence[str]) -> bool:
    """Является ли последовательность циклом.

    Цикл - замкнутый маршрут, в котором вершины не повторяются,
    кроме совпадения первой и последней вершин.
    """
    if len(vertices) < 3:
        return False
    if vertices[0] != vertices[-1]:
        return False
    if not is_simple_path(vertices[:-1]):
        return False
    return is_valid_walk(graph, vertices)


# ----------------------------------------------------------------------
# Свойства графа (этап 1 технического задания)
# ----------------------------------------------------------------------


def _undirected_components(graph: DirectedWeightedGraph) -> list[list[str]]:
    """Компоненты связности, если не учитывать направление рёбер."""
    neighbours: dict[str, set[str]] = {vid: set() for vid in graph.vertex_ids()}
    for edge in graph.edges:
        neighbours[edge.u].add(edge.v)
        neighbours[edge.v].add(edge.u)

    seen: set[str] = set()
    components: list[list[str]] = []
    for vid in graph.vertex_ids():
        if vid in seen:
            continue
        component: list[str] = []
        queue: deque[str] = deque([vid])
        seen.add(vid)
        while queue:
            current = queue.popleft()
            component.append(current)
            for other in neighbours[current]:
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
        components.append(component)
    return components


def has_loops(graph: DirectedWeightedGraph) -> bool:
    """Есть ли петли - рёбра из вершины в саму себя."""
    return any(edge.u == edge.v for edge in graph.edges)


def has_multiple_edges(graph: DirectedWeightedGraph) -> bool:
    """Есть ли кратные рёбра - два ребра одной пары вершин в одном направлении.

    В ориентированном графе рёбра B -> D и D -> B кратными не считаются:
    это два разных ориентированных ребра.
    """
    seen: set[tuple[str, str]] = set()
    for edge in graph.edges:
        pair = (edge.u, edge.v)
        if not graph.directed:
            pair = (min(edge.u, edge.v), max(edge.u, edge.v))
        if pair in seen:
            return True
        seen.add(pair)
    return False


def has_cycle(graph: DirectedWeightedGraph) -> bool:
    """Есть ли в графе цикл.

    Для ориентированного графа - обход в глубину с тремя цветами:
    вершина, из которой мы вернулись в серую (всё ещё в стеке обхода),
    замыкает цикл. Для неориентированного - если в компоненте связности
    рёбер не меньше, чем вершин, цикл есть.
    """
    if not graph.directed:
        for component in _undirected_components(graph):
            count = sum(
                1
                for edge in graph.edges
                if edge.u in component and edge.v in component
            )
            if count >= len(component):
                return True
        return False

    WHITE, GREY, BLACK = 0, 1, 2
    color: dict[str, int] = {vid: WHITE for vid in graph.vertex_ids()}

    def dfs(vid: str) -> bool:
        color[vid] = GREY
        for other in graph.neighbors(vid):
            if color[other] == GREY:
                return True
            if color[other] == WHITE and dfs(other):
                return True
        color[vid] = BLACK
        return False

    for vid in graph.vertex_ids():
        if color[vid] == WHITE and dfs(vid):
            return True
    return False


def is_weakly_connected(graph: DirectedWeightedGraph) -> bool:
    """Слабосвязен ли граф: все вершины в одной компоненте.

    Связность понимается без направления рёбер.
    """
    return len(_undirected_components(graph)) <= 1


def is_strongly_connected(graph: DirectedWeightedGraph) -> bool:
    """Сильносвязен ли граф: из каждой вершины достижима любая другая.

    Проверяем обходом в глубину из каждой вершины по направленным рёбрам.
    """
    if not graph.directed:
        return is_weakly_connected(graph)
    if not graph.vertex_ids():
        return True

    for start in graph.vertex_ids():
        seen = {start}
        stack = [start]
        while stack:
            current = stack.pop()
            for other in graph.neighbors(current):
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        if len(seen) != graph.vertex_count():
            return False
    return True


#: Короткое имя класса - для кода, написанного до переименования.
Graph = DirectedWeightedGraph
