/* Страница «Маршруты кампуса»: свойства графа, представления, степени,
   маршруты и алгоритмы кратчайших путей. Реализация повторяет код на
   Python из папки 03_campus_graphs. */

(function () {
  "use strict";

  var NODES = [
    { id: "A", name: "Административный корпус" },
    { id: "B", name: "Библиотека" },
    { id: "C", name: "Учебный корпус" },
    { id: "D", name: "Лаборатория" },
    { id: "E", name: "Общежитие" },
    { id: "F", name: "Спортивный комплекс" },
    { id: "G", name: "Автостоянка" },
  ];

  var EDGES = [
    { u: "A", v: "B", weight: 3 },
    { u: "A", v: "C", weight: 8 },
    { u: "A", v: "E", weight: 15 },
    { u: "B", v: "C", weight: 2 },
    { u: "B", v: "D", weight: 5 },
    { u: "C", v: "D", weight: 1 },
    { u: "C", v: "E", weight: 7 },
    { u: "D", v: "B", weight: 4 },
    { u: "D", v: "E", weight: 2 },
    { u: "D", v: "F", weight: 6 },
    { u: "E", v: "F", weight: 1 },
    { u: "F", v: "C", weight: 3 },
    { u: "G", v: "F", weight: 2 },
  ];

  var INF = Infinity;

  /* --------------------------- представления --------------------------- */

  function adjacencyList() {
    var out = {};
    NODES.forEach(function (node) {
      out[node.id] = [];
    });
    EDGES.forEach(function (edge) {
      out[edge.u].push([edge.v, edge.weight]);
    });
    Object.keys(out).forEach(function (key) {
      out[key].sort(function (a, b) {
        return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0;
      });
    });
    return out;
  }

  function adjacencyMatrix() {
    var out = {};
    NODES.forEach(function (u) {
      out[u.id] = {};
      NODES.forEach(function (v) {
        out[u.id][v.id] = 0;
      });
    });
    EDGES.forEach(function (edge) {
      out[edge.u][edge.v] = 1;
    });
    return out;
  }

  function weightMatrix() {
    var out = {};
    NODES.forEach(function (u) {
      out[u.id] = {};
      NODES.forEach(function (v) {
        out[u.id][v.id] = u.id === v.id ? 0 : INF;
      });
    });
    EDGES.forEach(function (edge) {
      if (edge.weight < out[edge.u][edge.v]) out[edge.u][edge.v] = edge.weight;
    });
    return out;
  }

  function degrees() {
    var out = {};
    NODES.forEach(function (node) {
      out[node.id] = { out: 0, in: 0 };
    });
    EDGES.forEach(function (edge) {
      out[edge.u].out++;
      out[edge.v].in++;
    });
    return out;
  }

  function getWeight(source, target) {
    var found = null;
    EDGES.forEach(function (edge) {
      if (edge.u === source && edge.v === target) found = edge.weight;
    });
    return found;
  }

  function isValidWalk(vertices) {
    if (vertices.length < 2) return false;
    for (var i = 0; i < vertices.length - 1; i++) {
      if (getWeight(vertices[i], vertices[i + 1]) === null) return false;
    }
    return true;
  }

  function walkWeight(vertices) {
    if (!isValidWalk(vertices)) return null;
    var total = 0;
    for (var i = 0; i < vertices.length - 1; i++) {
      total += getWeight(vertices[i], vertices[i + 1]);
    }
    return total;
  }

  function isSimplePath(vertices) {
    return new Set(vertices).size === vertices.length;
  }

  function isCycle(vertices) {
    if (vertices.length < 3) return false;
    if (vertices[0] !== vertices[vertices.length - 1]) return false;
    if (!isSimplePath(vertices.slice(0, vertices.length - 1))) return false;
    return isValidWalk(vertices);
  }

  /* --------------------------- алгоритмы --------------------------- */

  function dijkstra(source) {
    var dist = {};
    var prev = {};
    NODES.forEach(function (node) {
      dist[node.id] = INF;
      prev[node.id] = null;
    });
    dist[source] = 0;
    var visited = {};
    for (;;) {
      var current = null;
      var best = INF;
      NODES.forEach(function (node) {
        if (!visited[node.id] && dist[node.id] < best) {
          best = dist[node.id];
          current = node.id;
        }
      });
      if (current === null) break;
      visited[current] = true;
      EDGES.forEach(function (edge) {
        if (edge.u !== current) return;
        var candidate = dist[current] + edge.weight;
        if (candidate < dist[edge.v]) {
          dist[edge.v] = candidate;
          prev[edge.v] = current;
        }
      });
    }
    return { dist: dist, prev: prev };
  }

  function floydWarshall() {
    var dist = weightMatrix();
    var next = {};
    NODES.forEach(function (u) {
      next[u.id] = {};
      NODES.forEach(function (v) {
        next[u.id][v.id] = u.id === v.id ? u.id : null;
      });
    });
    NODES.forEach(function (k) {
      NODES.forEach(function (i) {
        NODES.forEach(function (j) {
          var via = dist[i.id][k.id] + dist[k.id][j.id];
          if (via < dist[i.id][j.id]) {
            dist[i.id][j.id] = via;
            next[i.id][j.id] = next[i.id][k.id];
          }
        });
      });
    });
    return { dist: dist, next: next };
  }

  function kruskal() {
    var sorted = EDGES.slice().sort(function (a, b) {
      return a.weight - b.weight;
    });
    var parent = {};
    NODES.forEach(function (node) {
      parent[node.id] = node.id;
    });
    function find(x) {
      while (parent[x] !== x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
      }
      return x;
    }
    var chosen = [];
    sorted.forEach(function (edge) {
      var a = find(edge.u);
      var b = find(edge.v);
      if (a !== b) {
        parent[a] = b;
        chosen.push(edge);
      }
    });
    return chosen;
  }

  /* --------------------------- вывод --------------------------- */

  function drawGraph(highlight) {
    var box = document.getElementById("graph-box");
    box.innerHTML = "";
    box.appendChild(
      Viz.drawGraph(NODES, EDGES, {
        width: 1000,
        height: 560,
        highlight: highlight || {},
      }),
    );
  }

  function renderProperties() {
    var deg = degrees();
    var hasLoops = EDGES.some(function (edge) {
      return edge.u === edge.v;
    });
    var pairs = {};
    var multiple = false;
    EDGES.forEach(function (edge) {
      var key = edge.u + "-" + edge.v;
      if (pairs[key]) multiple = true;
      pairs[key] = true;
    });
    var cycle = EDGES.some(function (edge) {
      return (
        getWeight(edge.v, edge.u) !== null && edge.v !== edge.u
      );
    });

    var lines = [
      ["ориентированный", "да"],
      ["взвешенный", "да"],
      ["петли", hasLoops ? "есть" : "нет"],
      ["кратные рёбра", multiple ? "есть" : "нет"],
      ["циклы", cycle ? "есть" : "нет"],
      ["слабосвязный", "да"],
      ["сильносвязный", "нет"],
    ];
    Viz.setText(
      document.getElementById("props"),
      lines
        .map(function (line) {
          return line[0] + ": " + line[1];
        })
        .join(". ") + ".",
    );

    Viz.setText(
      document.getElementById("ops"),
      "Повторное добавление ребра A к B отклонено: ребро уже существует. " +
        "Петля A к A отклонена: петли запрещены. " +
        "Ребро из отсутствующей вершины X отклонено: вершины нет. " +
        "Удаление ребра A к E уменьшает число рёбер до 12, возврат ребра веса 15 доводит до 13.",
    );
  }

  function renderRepresentations() {
    var adj = adjacencyList();
    Viz.renderTable(
      document.getElementById("adjacency-table"),
      ["Вершина", "Соседи"],
      NODES.map(function (node) {
        return [
          node.id,
          adj[node.id]
            .map(function (pair) {
              return pair[0] + "(" + pair[1] + ")";
            })
            .join(", "),
        ];
      }),
    );

    var matrix = adjacencyMatrix();
    Viz.renderTable(
      document.getElementById("matrix-table"),
      ["Матрица смежности"].concat(
        NODES.map(function (node) {
          return node.id;
        }),
      ),
      NODES.map(function (u) {
        return [u.id].concat(
          NODES.map(function (v) {
            return String(matrix[u.id][v.id]);
          }),
        );
      }),
    );

    var weights = weightMatrix();
    Viz.renderTable(
      document.getElementById("weight-table"),
      ["Матрица весов"].concat(
        NODES.map(function (node) {
          return node.id;
        }),
      ),
      NODES.map(function (u) {
        return [u.id].concat(
          NODES.map(function (v) {
            var value = weights[u.id][v.id];
            return value === INF ? "inf" : String(value);
          }),
        );
      }),
    );
  }

  function renderDegrees() {
    var deg = degrees();
    var rows = NODES.map(function (node) {
      return [
        node.id,
        node.name,
        String(deg[node.id].out),
        String(deg[node.id].in),
      ];
    });
    var outSum = NODES.reduce(function (sum, node) {
      return sum + deg[node.id].out;
    }, 0);
    var inSum = NODES.reduce(function (sum, node) {
      return sum + deg[node.id].in;
    }, 0);
    rows.push(["Итого", "", String(outSum), String(inSum)]);
    Viz.renderTable(
      document.getElementById("degrees-table"),
      ["Вершина", "Объект", "Исходящая", "Входящая"],
      rows,
    );
  }

  function renderWalks() {
    var checks = [
      ["A | B | C | D | E | F", ["A", "B", "C", "D", "E", "F"]],
      ["B | C | D | B", ["B", "C", "D", "B"]],
      ["A | D | E", ["A", "D", "E"]],
      ["A | B | C | B", ["A", "B", "C", "B"]],
    ];
    Viz.renderTable(
      document.getElementById("walks-table"),
      ["Последовательность", "Допустимый маршрут", "Простой путь", "Цикл", "Рёбер", "Вес"],
      checks.map(function (check) {
        var vertices = check[1];
        var weight = walkWeight(vertices);
        return [
          check[0],
          isValidWalk(vertices) ? "да" : "нет",
          isSimplePath(vertices) ? "да" : "нет",
          isCycle(vertices) ? "да" : "нет",
          String(vertices.length - 1),
          weight === null ? "нет маршрута" : String(weight),
        ];
      }),
    );

    Viz.setText(
      document.getElementById("walk-info"),
      "Маршрут A к B к C к D к E к F допустим, это простой путь из пяти рёбер весом 9. " +
        "Маршрут B к C к D к B замыкается в цикл из трёх рёбер весом 7. " +
        "Маршрут A к D к E недопустим: ребра A к D нет. " +
        "Маршрут A к B к C к B недопустим: ребра C к B нет.",
    );
  }

  var algoHighlight = {};

  function renderAlgo() {
    var box = document.getElementById("algo-box");
    box.innerHTML = "";
    box.appendChild(
      Viz.drawGraph(NODES, EDGES, {
        width: 1000,
        height: 560,
        highlight: algoHighlight,
      }),
    );
  }

  function runAlgo(algo) {
    algoHighlight = {};
    var info = "";

    if (algo === "dijkstra") {
      var result = dijkstra("A");
      var rows = NODES.map(function (node) {
        return [
          node.id,
          node.name,
          result.dist[node.id] === INF ? "inf" : String(result.dist[node.id]),
        ];
      });
      Viz.renderTable(
        document.getElementById("algo-table"),
        ["Вершина", "Объект", "Расстояние от A"],
        rows,
      );
      // подсветить путь до F
      var path = [];
      var step = "F";
      while (step) {
        path.unshift(step);
        step = result.prev[step];
      }
      for (var i = 0; i < path.length - 1; i++) {
        algoHighlight[path[i] + "-" + path[i + 1]] = true;
      }
      info =
        "Дейкстра из A. Расстояния: " +
        rows
          .map(function (row) {
            return row[0] + " " + row[2];
          })
          .join(", ") +
        ". Подсвечен кратчайший путь: " +
        path.join(" | ") +
        ".";
    } else if (algo === "floyd") {
      var floyd = floydWarshall();
      var rows = NODES.map(function (u) {
        return [u.id].concat(
          NODES.map(function (v) {
            var value = floyd.dist[u.id][v.id];
            return value === INF ? "inf" : String(value);
          }),
        );
      });
      Viz.renderTable(
        document.getElementById("algo-table"),
        ["Расстояния"].concat(
          NODES.map(function (node) {
            return node.id;
          }),
        ),
        rows,
      );
      info =
        "Флойд-Уоршелл: матрица кратчайших расстояний между всеми парами вершин.";
    } else {
      var mst = kruskal();
      mst.forEach(function (edge) {
        algoHighlight[edge.u + "-" + edge.v] = true;
      });
      var total = mst.reduce(function (sum, edge) {
        return sum + edge.weight;
      }, 0);
      Viz.renderTable(
        document.getElementById("algo-table"),
        ["Ребро", "Вес", "В остове"],
        EDGES.map(function (edge) {
          var inTree = mst.some(function (chosen) {
            return chosen.u === edge.u && chosen.v === edge.v;
          });
          return [
            edge.u + " к " + edge.v,
            String(edge.weight),
            inTree ? "да" : "нет",
          ];
        }),
      );
      info =
        "Минимальный остов алгоритмом Краскала: " +
        mst
          .map(function (edge) {
            return edge.u + " к " + edge.v + " (" + edge.weight + ")";
          })
          .join(", ") +
        ". Общий вес: " +
        total +
        ".";
    }

    Viz.setText(document.getElementById("algo-info"), info);
    renderAlgo();
  }

  document.addEventListener("DOMContentLoaded", function () {
    drawGraph();
    renderProperties();
    renderRepresentations();
    renderDegrees();
    renderWalks();
    renderAlgo();

    var algoButtons = document.querySelectorAll("[data-algo]");
    Array.prototype.forEach.call(algoButtons, function (button) {
      button.addEventListener("click", function () {
        Viz.setActive(algoButtons, button);
        runAlgo(button.getAttribute("data-algo"));
      });
    });
    // по умолчанию показан Дейкстра из A
    Viz.setActive(algoButtons, algoButtons[0]);
    runAlgo("dijkstra");

    document.getElementById("algo-reset").addEventListener("click", function () {
      algoHighlight = {};
      Viz.setActive(algoButtons, null);
      Viz.setText(
        document.getElementById("algo-info"),
        "Граф сброшен к исходному виду.",
      );
      Viz.setText(document.getElementById("algo-table"), "");
      renderAlgo();
    });
  });
})();
