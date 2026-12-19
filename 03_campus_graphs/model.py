"""Модель предметной области «маршруты кампуса».

Модуль описывает элементы графа сети маршрутов:

    Vertex   - объект учебного кампуса (вершина графа);
    Edge     - маршрут между двумя объектами (ребро графа);
    EdgeKind - тип маршрута: пешеходный или транспортный.

Здесь же собраны фабрики демонстрационных графов:

    make_campus_graph()   - основной неориентированный граф кампуса;
    make_campus_dag()     - ациклический ориентированный вариант того же графа;
    make_delta_graph()    - вспомогательный граф с дельта-весами: вес ребра равен
                            изменению времени в минутах (отрицательный вес означает
                            экономию времени). Нужен для демонстрации Беллмана-Форда,
                            отрицательных весов и отрицательного цикла.

Все веса - целые числа минут.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # импорт только для подсказок типов, без циклической зависимости
    from graph import Graph, make_task_graph


class EdgeKind(str, Enum):
    """Тип маршрута между объектами кампуса.

    WALK    - пеший маршрут (движение по тропам и дорожкам кампуса);
    TRANSIT - транспортный маршрут (автобус, маршрутка, велосипедная станция).
    """

    WALK = "пешком"
    TRANSIT = "транспорт"

    def __str__(self) -> str:
        """Человекочитаемое имя типа маршрута."""
        return self.value


# Короткие константы для читаемости кода и таблиц рёбер.
WALK = EdgeKind.WALK
TRANSIT = EdgeKind.TRANSIT


@dataclass(slots=True, frozen=True)
class Vertex:
    """Объект кампуса - вершина графа.

    Атрибуты:
        id:   строковый идентификатор (например, "MAIN");
        name: отображаемое название объекта (например, "Главный корпус").
    """

    id: str
    name: str

    def __str__(self) -> str:
        return f"{self.id} «{self.name}»"


@dataclass(slots=True, frozen=True)
class Edge:
    """Маршрут между двумя объектами кампуса - ребро графа.

    Атрибуты:
        u:      идентификатор вершины-источника;
        v:      идентификатор вершины-приёмника;
        weight: вес ребра, время в минутах;
        kind:   тип маршрута (пешком или транспорт).
    """

    u: str
    v: str
    weight: int
    kind: EdgeKind = EdgeKind.WALK

    def __str__(self) -> str:
        return f"{self.u} - {self.v} ({self.weight} мин, {self.kind})"


# ---------------------------------------------------------------------------
# Исходные данные из технического задания: 7 вершин, 13 рёбер.
#
# Рёбра добавляются строго в указанном порядке, вес - время в минутах.
# ---------------------------------------------------------------------------

TASK_VERTICES: tuple[Vertex, ...] = (
    Vertex("A", "Административный корпус"),
    Vertex("B", "Библиотека"),
    Vertex("C", "Учебный корпус"),
    Vertex("D", "Лаборатория"),
    Vertex("E", "Общежитие"),
    Vertex("F", "Спортивный комплекс"),
    Vertex("G", "Автостоянка"),
)

TASK_EDGES: tuple[Edge, ...] = (
    Edge("A", "B", 3),
    Edge("A", "C", 8),
    Edge("A", "E", 15),
    Edge("B", "C", 2),
    Edge("B", "D", 5),
    Edge("C", "D", 1),
    Edge("C", "E", 7),
    Edge("D", "B", 4),
    Edge("D", "E", 2),
    Edge("D", "F", 6),
    Edge("E", "F", 1),
    Edge("F", "C", 3),
    Edge("G", "F", 2),
)


def task_vertices() -> list[Vertex]:
    """Вернуть вершины исходного графа из задания (7 штук)."""
    return list(TASK_VERTICES)


def task_edges() -> list[Edge]:
    """Вернуть рёбра исходного графа из задания (13 штук)."""
    return list(TASK_EDGES)


def make_task_graph() -> "Graph":
    """Собрать исходный ориентированный граф из технического задания.

    7 вершин (A-G) и 13 ориентированных рёбер с весами в минутах.
    Рёбра добавляются строго в указанном в задании порядке.
    """
    from graph import Graph  # noqa: PLC0415 - локальный импорт снимает цикл

    return Graph(vertices=task_vertices(), edges=task_edges(), directed=True)


# Демонстрационные данные основного графа кампуса: 10 вершин, 23 ребра.
CAMPUS_VERTICES: tuple[Vertex, ...] = (
    Vertex("MAIN", "Главный корпус"),
    Vertex("LIB", "Библиотека"),
    Vertex("AUD", "Аудиторийный корпус"),
    Vertex("LAB", "Лаборатория"),
    Vertex("TECH", "Технический корпус"),
    Vertex("CANTEEN", "Столовая"),
    Vertex("SPORT", "Спортивный зал"),
    Vertex("DORM", "Общежитие"),
    Vertex("PARK", "Парковка"),
    Vertex("ACT", "Актовый зал"),
)

CAMPUS_EDGES: tuple[Edge, ...] = (
    Edge("MAIN", "LIB", 5, WALK),
    Edge("MAIN", "AUD", 3, WALK),
    Edge("MAIN", "PARK", 7, WALK),
    Edge("MAIN", "CANTEEN", 6, WALK),
    Edge("MAIN", "CANTEEN", 3, TRANSIT),      # параллельное ребро: автобус быстрее
    Edge("LIB", "AUD", 4, WALK),
    Edge("LIB", "LAB", 8, WALK),
    Edge("LIB", "CANTEEN", 7, TRANSIT),
    Edge("LIB", "PARK", 10, TRANSIT),
    Edge("AUD", "LAB", 6, WALK),
    Edge("AUD", "ACT", 5, WALK),
    Edge("AUD", "TECH", 4, WALK),
    Edge("ACT", "MAIN", 4, WALK),
    Edge("ACT", "TECH", 10, WALK),
    Edge("ACT", "CANTEEN", 8, WALK),
    Edge("LAB", "TECH", 3, TRANSIT),
    Edge("TECH", "DORM", 6, TRANSIT),
    Edge("TECH", "SPORT", 9, TRANSIT),
    Edge("DORM", "PARK", 5, TRANSIT),
    Edge("DORM", "CANTEEN", 12, WALK),
    Edge("SPORT", "CANTEEN", 9, WALK),
    Edge("SPORT", "PARK", 8, TRANSIT),
    Edge("SPORT", "DORM", 11, WALK),
)

# Порядок объектов вдоль «маршрутного потока»: от въезда на кампус к общежитию.
# По этому порядку рёбра однонаправленного варианта ориентируются от раннего
# объекта к позднему, поэтому полученный ориентированный граф заведомо ацикличен.
CAMPUS_ROUTE_ORDER: tuple[str, ...] = (
    "PARK",
    "MAIN",
    "AUD",
    "LIB",
    "ACT",
    "LAB",
    "TECH",
    "CANTEEN",
    "SPORT",
    "DORM",
)


def campus_vertices() -> list[Vertex]:
    """Вернуть список объектов демонстрационного кампуса (10 штук)."""
    return list(CAMPUS_VERTICES)


def campus_edges() -> list[Edge]:
    """Вернуть список маршрутов демонстрационного кампуса (23 ребра)."""
    return list(CAMPUS_EDGES)


def make_campus_graph(directed: bool = False) -> "Graph":
    """Собрать демонстрационный граф кампуса.

    Аргументы:
        directed: если True, рёбра добавляются в одном направлении (u -> v);
                  если False (по умолчанию), граф неориентированный.

    Импорт Graph выполняется внутри функции: модуль graph импортирует модель,
    поэтому прямой импорт на уровне модуля создал бы циклическую зависимость.
    """
    from graph import Graph  # noqa: PLC0415 - локальный импорт снимает цикл

    return Graph(vertices=campus_vertices(), edges=campus_edges(), directed=directed)


def make_campus_dag() -> "Graph":
    """Собрать ациклический ориентированный вариант графа кампуса.

    Каждое ребро направляется от более раннего объекта в CAMPUS_ROUTE_ORDER
    к более позднему, поэтому циклов в графе нет и применима топологическая
    сортировка алгоритмом Кана.
    """
    from graph import Graph  # noqa: PLC0415 - локальный импорт снимает цикл

    order_index = {vid: i for i, vid in enumerate(CAMPUS_ROUTE_ORDER)}
    graph = Graph(vertices=campus_vertices(), directed=True)
    for edge in CAMPUS_EDGES:
        u, v = edge.u, edge.v
        if order_index[u] <= order_index[v]:
            graph.add_edge(u, v, edge.weight, edge.kind)
        else:
            graph.add_edge(v, u, edge.weight, edge.kind)
    return graph


def make_delta_graph(with_negative_cycle: bool = False) -> "Graph":
    """Собрать вспомогательный ориентированный граф с дельта-весами.

    Вес ребра - изменение времени в минутах относительно пешеходного
    маршрута: отрицательное значение означает экономию времени.

    Аргументы:
        with_negative_cycle: если True, в граф добавляется отрицательный цикл
                             MAIN -> LIB -> MAIN (сумма весов -5 минут).
    """
    from graph import Graph  # noqa: PLC0415 - локальный импорт снимает цикл

    vertices = [
        Vertex("MAIN", "Главный корпус"),
        Vertex("LIB", "Библиотека"),
        Vertex("AUD", "Аудиторийный корпус"),
        Vertex("CANTEEN", "Столовая"),
        Vertex("PARK", "Парковка"),
    ]
    graph = Graph(vertices=vertices, directed=True)
    if with_negative_cycle:
        graph.add_edge("MAIN", "LIB", -10, TRANSIT)
        graph.add_edge("LIB", "MAIN", 5, WALK)
    else:
        graph.add_edge("MAIN", "LIB", -4, TRANSIT)
    graph.add_edge("LIB", "AUD", 3, WALK)
    graph.add_edge("MAIN", "AUD", 6, WALK)
    graph.add_edge("AUD", "LIB", 10, WALK)
    graph.add_edge("MAIN", "CANTEEN", -2, TRANSIT)
    graph.add_edge("CANTEEN", "PARK", 5, WALK)
    graph.add_edge("LIB", "PARK", 8, WALK)
    graph.add_edge("AUD", "PARK", 4, WALK)
    graph.add_edge("CANTEEN", "LIB", 7, WALK)
    return graph
