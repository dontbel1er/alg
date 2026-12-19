/* Страница «Диспетчер заявок»: дерево поиска, обходы, поиск, удаление,
   куча и сортировка. Реализация повторяет код на Python из папки
   01_dispatcher, чтобы страница показывала те же результаты. */

(function () {
  "use strict";

  /* исходные заявки из задания */
  var REQUESTS = [
    { id: 50, title: "Ошибка оплаты", priority: 9 },
    { id: 30, title: "Сброс пароля", priority: 4 },
    { id: 70, title: "Интеграция API", priority: 13 },
    { id: 20, title: "Изменение профиля", priority: 2 },
    { id: 40, title: "Ошибка отчёта", priority: 7 },
    { id: 60, title: "Настройка уведомлений", priority: 11 },
    { id: 80, title: "Сбой сервера", priority: 15 },
    { id: 10, title: "Удаление аккаунта", priority: 1 },
    { id: 25, title: "Проблема входа", priority: 3 },
    { id: 35, title: "Экспорт данных", priority: 5 },
    { id: 45, title: "Возврат платежа", priority: 8 },
    { id: 55, title: "Подключение тарифа", priority: 10 },
    { id: 65, title: "Ошибка синхронизации", priority: 12 },
    { id: 75, title: "Недоступна база данных", priority: 14 },
    { id: 90, title: "Обновление реквизитов", priority: 6 },
  ];

  /* ------------------------------ дерево ------------------------------ */

  function makeNode(request) {
    return {
      request: request,
      left: null,
      right: null,
    };
  }

  function insert(root, request) {
    if (!root) return makeNode(request);
    if (request.id < root.request.id) {
      root.left = insert(root.left, request);
    } else if (request.id > root.request.id) {
      root.right = insert(root.right, request);
    } else {
      throw new Error("Заявка с id=" + request.id + " уже есть в дереве");
    }
    return root;
  }

  function buildTree(list) {
    var root = null;
    list.forEach(function (request) {
      root = insert(root, request);
    });
    return root;
  }

  function search(root, requestId) {
    var path = [];
    var node = root;
    while (node) {
      path.push(node.request.id);
      if (node.request.id === requestId) {
        return { found: node.request, path: path };
      }
      node =
        requestId < node.request.id ? node.left : node.right;
    }
    return { found: null, path: path };
  }

  function preorder(node, out) {
    out = out || [];
    if (!node) return out;
    out.push(node.request.id);
    preorder(node.left, out);
    preorder(node.right, out);
    return out;
  }

  function inorder(node, out) {
    out = out || [];
    if (!node) return out;
    inorder(node.left, out);
    out.push(node.request.id);
    inorder(node.right, out);
    return out;
  }

  function postorder(node, out) {
    out = out || [];
    if (!node) return out;
    postorder(node.left, out);
    postorder(node.right, out);
    out.push(node.request.id);
    return out;
  }

  function levelOrder(root) {
    var out = [];
    if (!root) return out;
    var queue = [root];
    while (queue.length) {
      var node = queue.shift();
      out.push(node.request.id);
      if (node.left) queue.push(node.left);
      if (node.right) queue.push(node.right);
    }
    return out;
  }

  function countNodes(node) {
    if (!node) return 0;
    return 1 + countNodes(node.left) + countNodes(node.right);
  }

  function countLeaves(node) {
    if (!node) return 0;
    if (!node.left && !node.right) return 1;
    return countLeaves(node.left) + countLeaves(node.right);
  }

  function treeHeight(node) {
    if (!node) return 0;
    return 1 + Math.max(treeHeight(node.left), treeHeight(node.right));
  }

  function findMin(node) {
    if (!node) return null;
    while (node.left) node = node.left;
    return node.request;
  }

  function findMax(node) {
    if (!node) return null;
    while (node.right) node = node.right;
    return node.request;
  }

  function getDepth(node, requestId) {
    if (!node) return 0;
    if (node.request.id === requestId) return 0;
    if (requestId < node.request.id) {
      return 1 + getDepth(node.left, requestId);
    }
    return 1 + getDepth(node.right, requestId);
  }

  function validateBst(node, low, high) {
    if (!node) return true;
    var value = node.request.id;
    if (low !== null && value <= low) return false;
    if (high !== null && value >= high) return false;
    return (
      validateBst(node.left, low, value) && validateBst(node.right, value, high)
    );
  }

  function deleteNode(root, requestId) {
    if (!root) return null;
    if (requestId < root.request.id) {
      root.left = deleteNode(root.left, requestId);
      return root;
    }
    if (requestId > root.request.id) {
      root.right = deleteNode(root.right, requestId);
      return root;
    }
    if (!root.left) return root.right;
    if (!root.right) return root.left;
    // два потомка: переносим симметричного преемника вместе с заявкой
    var successorParent = root.right;
    var successor = root.right;
    while (successor.left) {
      successorParent = successor;
      successor = successor.left;
    }
    root.request = successor.request;
    successorParent.left = deleteNode(successorParent.left, successor.request.id);
    return root;
  }

  /* ------------------------------ куча ------------------------------ */

  function keyOf(request) {
    return [request.priority, request.id];
  }

  function greater(a, b) {
    var ka = keyOf(a);
    var kb = keyOf(b);
    if (ka[0] !== kb[0]) return ka[0] > kb[0];
    return ka[1] > kb[1];
  }

  function siftDown(data, heapSize, index) {
    for (;;) {
      var left = 2 * index + 1;
      var right = 2 * index + 2;
      var largest = index;
      if (left < heapSize && greater(data[left], data[largest])) largest = left;
      if (right < heapSize && greater(data[right], data[largest])) largest = right;
      if (largest === index) return;
      var tmp = data[index];
      data[index] = data[largest];
      data[largest] = tmp;
      index = largest;
    }
  }

  function buildMaxHeap(data) {
    for (var i = Math.floor(data.length / 2) - 1; i >= 0; i--) {
      siftDown(data, data.length, i);
    }
    return data;
  }

  function isMaxHeap(data) {
    for (var i = 0; i < Math.floor(data.length / 2); i++) {
      var left = 2 * i + 1;
      var right = 2 * i + 2;
      if (left < data.length && greater(data[left], data[i])) return false;
      if (right < data.length && greater(data[right], data[i])) return false;
    }
    return true;
  }

  function heapSortInPlace(data) {
    buildMaxHeap(data);
    for (var end = data.length - 1; end > 0; end--) {
      var tmp = data[0];
      data[0] = data[end];
      data[end] = tmp;
      siftDown(data, end, 0);
    }
    return data;
  }

  /* ------------------------------ вывод ------------------------------ */

  var tree = buildTree(REQUESTS);
  var lastDeleted = null;

  function treeBox(node, highlight, dark) {
    var box = document.getElementById("tree-box");
    box.innerHTML = "";
    box.appendChild(
      Viz.drawTree(node, { width: 1000, highlight: highlight || {}, dark: dark }),
    );
  }

  function renderStats(node) {
    Viz.setText(document.getElementById("stat-nodes"), String(countNodes(node)));
    Viz.setText(document.getElementById("stat-leaves"), String(countLeaves(node)));
    Viz.setText(document.getElementById("stat-height"), String(treeHeight(node)));
    var min = findMin(node);
    Viz.setText(
      document.getElementById("stat-min"),
      min ? String(min.id) : "-",
    );
  }

  function renderTraversals(node) {
    Viz.setText(
      document.getElementById("preorder"),
      preorder(node).join(", "),
    );
    Viz.setText(document.getElementById("inorder"), inorder(node).join(", "));
    Viz.setText(
      document.getElementById("postorder"),
      postorder(node).join(", "),
    );
    Viz.setText(
      document.getElementById("levelorder"),
      levelOrder(node).join(", "),
    );
  }

  function renderRequests() {
    Viz.renderTable(
      document.getElementById("requests-table"),
      ["id", "Наименование", "Приоритет"],
      REQUESTS.map(function (r) {
        return [String(r.id), r.title, String(r.priority)];
      }),
    );
  }

  function renderSearch() {
    var value = document.getElementById("search-id").value.trim();
    var id = parseInt(value, 10);
    var box = document.getElementById("search-box");
    var info = document.getElementById("search-info");
    box.innerHTML = "";
    if (isNaN(id)) {
      Viz.setText(info, "Введите идентификатор заявки.");
      return;
    }
    var result = search(tree, id);
    var highlight = {};
    result.path.forEach(function (step) {
      highlight[step] = true;
    });
    if (result.path.length > 1) {
      highlight[result.path[result.path.length - 2]] = true;
    }
    box.appendChild(
      Viz.drawTree(tree, { width: 1000, highlight: highlight }),
    );
    if (result.found) {
      Viz.setText(
        info,
        "Найдена заявка: " +
          result.found.id +
          " " +
          result.found.title +
          ", приоритет " +
          result.found.priority +
          ". Путь: " +
          result.path.join(" | ") +
          ". Глубина узла: " +
          getDepth(tree, id) +
          ".",
      );
    } else {
      Viz.setText(
        info,
        "Заявка с id=" +
          id +
          " не найдена. Просмотрено узлов: " +
          result.path.length +
          ", путь: " +
          result.path.join(" | ") +
          ".",
      );
    }
  }

  function renderDeletion() {
    var box = document.getElementById("del-box");
    var info = document.getElementById("del-info");
    box.innerHTML = "";
    box.appendChild(Viz.drawTree(tree, { width: 1000 }));
    Viz.setText(
      info,
      "Узлов: " +
        countNodes(tree) +
        ". Высота: " +
        treeHeight(tree) +
        ". Свойства БДП: " +
        (validateBst(tree, null, null) ? "выполнены" : "НАРУШЕНЫ") +
        ". Симметричный обход: " +
        inorder(tree).join(", ") +
        ".",
    );
  }

  function renderHeapAndSort() {
    var data = [];
    (function collect(node) {
      if (!node) return;
      collect(node.left);
      data.push(node.request);
      collect(node.right);
    })(tree);

    var before = data.map(function (r) {
      return r.id + "(" + r.priority + ")";
    });

    buildMaxHeap(data);

    var heapBox = document.getElementById("heap-box");
    heapBox.innerHTML = "";
    heapBox.appendChild(
      Viz.drawHeap(
        data.map(function (r) {
          return { label: r.id + "(" + r.priority + ")" };
        }),
        { width: 1000 },
      ),
    );

    Viz.setText(
      document.getElementById("heap-info"),
      "Исходный массив: " +
        before.join(", ") +
        ". Массив после построения кучи: " +
        data
          .map(function (r) {
            return r.id + "(" + r.priority + ")";
          })
          .join(", ") +
        ". Свойство максимальной кучи: " +
        (isMaxHeap(data) ? "выполнено" : "НАРУШЕНО") +
        ".",
    );

    var sorted = data.slice();
    heapSortInPlace(sorted);
    var sortBox = document.getElementById("sort-box");
    sortBox.innerHTML = "";
    sortBox.appendChild(
      Viz.drawHeap(
        sorted.map(function (r) {
          return { label: r.id + "(" + r.priority + ")" };
        }),
        { width: 1000 },
      ),
    );
    Viz.setText(
      document.getElementById("sort-info"),
      "Сортировка выполнена внутри переданного массива. Ключи не убывают: " +
        sorted
          .map(function (r) {
            return r.id + "(" + r.priority + ")";
          })
          .join(", ") +
        ". Первый элемент самая несрочная заявка, последний самая срочная.",
    );
  }

  function renderComplexity() {
    var rows = [
      ["Вставка в БДП", "O(h)", "O(log n) в среднем", "O(h) стек рекурсии"],
      ["Поиск в БДП", "O(h)", "O(log n) в среднем", "O(1) итеративно"],
      ["Удаление из БДП", "O(h)", "O(log n) в среднем", "O(h) стек рекурсии"],
      ["Обходы дерева", "O(n)", "O(n)", "O(h) рекурсия или O(w) очередь"],
      ["Характеристики", "O(n)", "O(n)", "O(h)"],
      ["Проверка свойств БДП", "O(n)", "O(n)", "O(h)"],
      ["Построение кучи, Флойд", "O(n)", "O(n)", "O(1)"],
      ["Проталкивание вверх и вниз", "O(log n)", "O(log n)", "O(1)"],
      ["Вставка и извлечение из кучи", "O(log n)", "O(log n)", "O(1)"],
      ["Сортировка кучей", "O(n log n)", "O(n log n)", "O(1), на месте"],
    ];
    Viz.renderTable(
      document.getElementById("complexity-table"),
      ["Операция", "В худшем", "В среднем", "Память"],
      rows,
    );
  }

  function renderAll() {
    treeBox(tree);
    renderStats(tree);
    renderTraversals(tree);
    renderDeletion();
    renderHeapAndSort();
  }

  document.addEventListener("DOMContentLoaded", function () {
    renderRequests();
    renderAll();
    renderComplexity();

    document.getElementById("search-btn").addEventListener("click", renderSearch);
    document.getElementById("search-id").addEventListener("keydown", function (e) {
      if (e.key === "Enter") renderSearch();
    });

    var delButtons = document.querySelectorAll("[data-del]");
    Array.prototype.forEach.call(delButtons, function (button) {
      button.addEventListener("click", function () {
        Viz.setActive(delButtons, button);
        var id = parseInt(button.getAttribute("data-del"), 10);
        var before = countNodes(tree);
        tree = deleteNode(tree, id);
        lastDeleted = id;
        renderAll();
        var info = document.getElementById("del-info");
        Viz.setText(
          info,
          "Удалён узел " +
            id +
            ". Узлов было " +
            before +
            ", стало " +
            countNodes(tree) +
            ". " +
            (id === 999 ? "Дерево не изменилось. " : "") +
            "Высота: " +
            treeHeight(tree) +
            ". Свойства БДП: " +
            (validateBst(tree, null, null) ? "выполнены" : "НАРУШЕНЫ") +
            ". Симметричный обход: " +
            inorder(tree).join(", ") +
            ".",
        );
      });
    });

    document.getElementById("reset-tree").addEventListener("click", function () {
      tree = buildTree(REQUESTS);
      lastDeleted = null;
      Viz.setActive(delButtons, null);
      renderAll();
      Viz.setText(
        document.getElementById("del-info"),
        "Дерево восстановлено из исходных 15 заявок.",
      );
    });
  });
})();
