/* Общие функции для страниц-заданий: отрисовка дерева, графа и кучи.
   Работают без сборки и без сервера: обычные <script src>. */

(function (global) {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";

  function el(name, attrs, text) {
    var node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      for (var key in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, key)) {
          node.setAttribute(key, attrs[key]);
        }
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  /* ----------------------- дерево ----------------------- */

  /* Уровни дерева: массив массивов узлов (узел = { id, label, priority }). */
  function treeLevels(root) {
    if (!root) return [];
    var levels = [[root]];
    var current = [root];
    while (current.length) {
      var next = [];
      current.forEach(function (node) {
        if (node.left) next.push(node.left);
        if (node.right) next.push(node.right);
      });
      if (!next.length) break;
      levels.push(next);
      current = next;
    }
    return levels;
  }

  /*
   * Отрисовать дерево в SVG.
   * options: { width, node, gapX, gapY, highlight: Set of id, dark }
   */
  function drawTree(root, options) {
    var opts = options || {};
    var cell = opts.cell || 74;
    var gapX = opts.gapX || 18;
    var gapY = opts.gapY || 74;
    var levels = treeLevels(root);
    var width = opts.width || 900;
    var highlight = opts.highlight || {};
    var dark = Boolean(opts.dark);

    if (!levels.length) {
      var empty = el("svg", { width: width, height: 80 });
      empty.appendChild(
        el("text", { x: 12, y: 40, class: "edge-label" }, "дерево пусто"),
      );
      return empty;
    }

    var positions = {};
    var maxNodes = 0;
    levels.forEach(function (level) {
      if (level.length > maxNodes) maxNodes = level.length;
    });

    var totalWidth = maxNodes * cell + (maxNodes - 1) * gapX;
    var startX = Math.max(8, (width - totalWidth) / 2);

    levels.forEach(function (level, depth) {
      var levelWidth = level.length * cell + (level.length - 1) * gapX;
      var x0 = startX + (totalWidth - levelWidth) / 2;
      level.forEach(function (node, index) {
        positions[node.id] = {
          x: x0 + index * (cell + gapX) + cell / 2,
          y: depth * (cell + gapY) + cell / 2,
        };
      });
    });

    var height = levels.length * (cell + gapY);
    var svg = el("svg", {
      width: width,
      height: height,
      viewBox: "0 0 " + width + " " + height,
    });

    // рёбра
    levels.forEach(function (level) {
      level.forEach(function (node) {
        [node.left, node.right].forEach(function (child) {
          if (!child) return;
          var from = positions[node.id];
          var to = positions[child.id];
          var isHi = highlight[node.id] && highlight[child.id];
          svg.appendChild(
            el("path", {
              class: isHi ? "edge-hi" : "edge",
              d:
                "M " + from.x + " " + from.y +
                " C " + from.x + " " + (from.y + to.y) / 2 +
                " " + to.x + " " + (from.y + to.y) / 2 +
                " " + to.x + " " + to.y,
            }),
          );
        });
      });
    });

    // узлы
    levels.forEach(function (level) {
      level.forEach(function (node) {
        var pos = positions[node.id];
        var isHi = highlight[node.id];
        svg.appendChild(
          el("circle", {
            class: isHi ? "node-circle" : "node-circle-alt",
            cx: pos.x,
            cy: pos.y,
            r: cell / 2 - 6,
          }),
        );
        svg.appendChild(
          el(
            "text",
            {
              class: "node-label",
              x: pos.x,
              y: pos.y - 2,
            },
            node.id,
          ),
        );
        svg.appendChild(
          el(
            "text",
            {
              class: "node-label",
              x: pos.x,
              y: pos.y + 13,
              "font-size": "9",
            },
            node.priority,
          ),
        );
      });
    });

    return svg;
  }

  /* ----------------------- граф ----------------------- */

  /*
   * Отрисовать ориентированный граф в SVG.
   * nodes: [{ id, name }], edges: [{ u, v, weight }], options: { width, height,
   * highlight: Set of "u-v", labels: bool, dark }
   */
  function drawGraph(nodes, edges, options) {
    var opts = options || {};
    var width = opts.width || 900;
    var height = opts.height || 520;
    var highlight = opts.highlight || {};
    var showLabels = opts.labels !== false;

    var svg = el("svg", {
      width: width,
      height: height,
      viewBox: "0 0 " + width + " " + height,
    });

    var count = nodes.length;
    var cx = width / 2;
    var cy = height / 2 - 10;
    var radius = Math.min(width, height) / 2 - 70;
    var positions = {};

    nodes.forEach(function (node, index) {
      var angle = (Math.PI * 2 * index) / count - Math.PI / 2;
      positions[node.id] = {
        x: cx + radius * Math.cos(angle),
        y: cy + radius * Math.sin(angle),
      };
    });

    // рёбра: направление показывается изгибом дуги, без стрелок
    // сгруппируем рёбра по неупорядоченной паре вершин
    var pairs = {};
    edges.forEach(function (edge) {
      var key =
        edge.u < edge.v
          ? edge.u + "|" + edge.v
          : edge.v + "|" + edge.u;
      if (!pairs[key]) pairs[key] = [];
      pairs[key].push(edge);
    });

    Object.keys(pairs).forEach(function (key) {
      var group = pairs[key];
      var bothWays = group.length > 1;

      group.forEach(function (edge, index) {
        var from = positions[edge.u];
        var to = positions[edge.v];
        if (!from || !to) return;
        var isHi = highlight[edge.u + "-" + edge.v];

        // направление: дуга выгибается в сторону, от которой рёбра нет
        var side = 1;
        if (bothWays) {
          side = index === 0 ? 1 : -1;
        } else {
          // одно направление: изгиб наружу от центра графа
          var midX = (from.x + to.x) / 2;
          var midY = (from.y + to.y) / 2;
          side =
            (from.x + to.x) / 2 >= width / 2 ? -1 : 1;
          if (Math.abs(from.y - to.y) > Math.abs(from.x - to.x)) {
            side = (from.y + to.y) / 2 >= height / 2 ? -1 : 1;
          }
          void midX;
          void midY;
        }

        var dx = to.x - from.x;
        var dy = to.y - from.y;
        var len = Math.sqrt(dx * dx + dy * dy) || 1;
        var ux = dx / len;
        var uy = dy / len;
        var r = 30;
        var x1 = from.x + ux * r;
        var y1 = from.y + uy * r;
        var x2 = to.x - ux * r;
        var y2 = to.y - uy * r;
        // асимметричный изгиб: у начала дуга идёт почти прямо,
        // у конца заметно заворачивает, поэтому видно, откуда
        // ребро выходит и куда приходит
        var bend = bothWays ? 46 : 34;
        var midX = (x1 + x2) / 2;
        var midY = (y1 + y2) / 2;
        var offX = -uy * bend * side;
        var offY = ux * bend * side;
        var c1x = x1 + (midX - x1) * 0.55 + offX * 0.35;
        var c1y = y1 + (midY - y1) * 0.55 + offY * 0.35;
        var c2x = x1 + (midX - x1) * 0.92 + offX;
        var c2y = y1 + (midY - y1) * 0.92 + offY;

        svg.appendChild(
          el("path", {
            class: isHi ? "edge-hi" : "edge",
            d:
              "M " + x1 + " " + y1 +
              " C " + c1x + " " + c1y +
              " " + c2x + " " + c2y +
              " " + x2 + " " + y2,
          }),
        );

        if (showLabels) {
          svg.appendChild(
            el(
              "text",
              {
                class: "edge-label",
                x: (x1 + x2) / 2 - uy * bend * side * 0.55,
                y: (y1 + y2) / 2 + ux * bend * side * 0.55,
              },
              edge.weight,
            ),
          );
        }
      });
    });

    // вершины
    nodes.forEach(function (node) {
      var pos = positions[node.id];
      svg.appendChild(
        el("circle", { class: "node-circle", cx: pos.x, cy: pos.y, r: 24 }),
      );
      svg.appendChild(
        el(
          "text",
          { class: "node-label", x: pos.x, y: pos.y + 4 },
          node.id,
        ),
      );
      if (node.name) {
        svg.appendChild(
          el(
            "text",
            {
              class: "edge-label",
              x: pos.x,
              y: pos.y + 44,
            },
            node.name,
          ),
        );
      }
    });

    return svg;
  }

  /* ----------------------- куча ----------------------- */

  /*
   * Отрисовать кучу в массиве: ячейки и уровни.
   * items: массив элементов (у каждого есть label), options: { width, cell }
   */
  function drawHeap(items, options) {
    var opts = options || {};
    var cell = opts.cell || 64;
    var gap = 8;
    var width = opts.width || 900;

    var count = items.length;
    var rows = 0;
    var perRow = 1;
    var index = 0;
    var rowStart = 0;
    while (index < count) {
      rowStart = index;
      perRow = Math.min(perRow * 2, count - index);
      index += perRow;
      rows++;
    }

    var svg = el("svg", {
      width: width,
      height: rows * (cell + gap),
      viewBox: "0 0 " + width + " " + rows * (cell + gap),
    });

    var levelStart = 0;
    var levelSize = 1;
    for (var row = 0; row < rows; row++) {
      var rowWidth = levelSize * cell + (levelSize - 1) * gap;
      var x0 = (width - rowWidth) / 2;
      for (var i = 0; i < levelSize && levelStart + i < count; i++) {
        var x = x0 + i * (cell + gap);
        var y = row * (cell + gap);
        var isTop = row === 0;
        svg.appendChild(
          el("rect", {
            class: isTop ? "heap-cell-top" : "heap-cell",
            x: x,
            y: y,
            width: cell,
            height: cell,
            rx: 3,
          }),
        );
        svg.appendChild(
          el(
            "text",
            {
              class: isTop ? "heap-text heap-text-top" : "heap-text",
              x: x + cell / 2,
              y: y + cell / 2 + 4,
            },
            items[levelStart + i].label,
          ),
        );
      }
      levelStart += levelSize;
      levelSize *= 2;
    }

    return svg;
  }

  /* ----------------------- таблицы ----------------------- */

  function renderTable(container, headers, rows) {
    if (!container) return;
    var html = "<table class='table'><thead><tr>";
    headers.forEach(function (head) {
      html += "<th>" + head + "</th>";
    });
    html += "</tr></thead><tbody>";
    rows.forEach(function (row) {
      html += "<tr>";
      row.forEach(function (cell) {
        html += "<td>" + cell + "</td>";
      });
      html += "</tr>";
    });
    html += "</tbody></table>";
    container.innerHTML = html;
  }

  function setText(container, text) {
    if (container) container.textContent = text;
  }

  /* ----------------------- группы кнопок ----------------------- */

  /*
   * Отметить активной одну кнопку в группе.
   * buttons: массив или NodeList кнопок, active: нажатая кнопка или null.
   * Остальные кнопки группы становятся бледными, так что сразу видно,
   * какой вариант выбран.
   */
  function setActive(buttons, active) {
    Array.prototype.forEach.call(buttons, function (button) {
      button.classList.toggle("is-active", button === active);
    });
  }

  /*
   * Навесить обработчик на группу кнопок с переключением активной.
   * selector: селектор кнопок внутри контейнера.
   * onSelect: функция (button, index), вызывается при нажатии.
   */
  function bindGroup(container, selector, onSelect) {
    if (!container) return;
    var buttons = container.querySelectorAll(selector);
    Array.prototype.forEach.call(buttons, function (button, index) {
      button.addEventListener("click", function () {
        setActive(buttons, button);
        if (onSelect) onSelect(button, index);
      });
    });
    return buttons;
  }

  /* Отметить в меню ссылку на текущую страницу. */
  function markCurrentNav() {
    var path = global.location.pathname.split("/").pop() || "index.html";
    var links = document.querySelectorAll(".nav a.nav-link");
    Array.prototype.forEach.call(links, function (link) {
      var href = (link.getAttribute("href") || "").split("/").pop();
      link.classList.toggle("is-current", href === path);
    });
  }

  global.Viz = {
    el: el,
    treeLevels: treeLevels,
    drawTree: drawTree,
    drawGraph: drawGraph,
    drawHeap: drawHeap,
    renderTable: renderTable,
    setText: setText,
    setActive: setActive,
    bindGroup: bindGroup,
    markCurrentNav: markCurrentNav,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", markCurrentNav);
  } else {
    markCurrentNav();
  }
})(window);
