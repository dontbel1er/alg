/* Страница «Динамическое программирование»: таблица числа маршрутов,
   маршрут минимального веса и сравнение двух подходов. Реализация
   повторяет код на Python из папок 04_dynamic_programming и
   05_grid_dp_tasks. */

(function () {
  "use strict";

  /* --------------------------- задача 2 --------------------------- */

  function countPaths(n, m) {
    var dp = [];
    for (var i = 0; i < n; i++) {
      dp.push([]);
      for (var j = 0; j < m; j++) dp[i].push(0);
    }
    dp[0][0] = 1;
    for (var i = 0; i < n; i++) {
      for (var j = 0; j < m; j++) {
        if (i === 0 && j === 0) continue;
        var value = 0;
        if (i > 0) value += dp[i - 1][j];
        if (j > 0) value += dp[i][j - 1];
        dp[i][j] = value;
      }
    }
    return dp;
  }

  function countPathsMemo(n, m) {
    var cache = {};
    function go(i, j) {
      if (i === 0 && j === 0) return 1;
      if (i < 0 || j < 0) return 0;
      var key = i + ":" + j;
      if (cache[key] !== undefined) return cache[key];
      var value = go(i - 1, j) + go(i, j - 1);
      cache[key] = value;
      return value;
    }
    return go(n - 1, m - 1);
  }

  /* --------------------------- задача 3 --------------------------- */

  function minPath(grid, includeEndpoints) {
    var n = grid.length;
    var m = grid[0].length;
    var cost = [];
    for (var i = 0; i < n; i++) {
      cost.push([]);
      for (var j = 0; j < m; j++) cost[i].push(0);
    }
    for (var i = 0; i < n; i++) {
      for (var j = 0; j < m; j++) {
        if (i === 0 && j === 0) {
          cost[0][0] = includeEndpoints ? grid[0][0] : 0;
          continue;
        }
        var best = Infinity;
        if (i > 0) best = Math.min(best, cost[i - 1][j]);
        if (j > 0) best = Math.min(best, cost[i][j - 1]);
        if (i > 0 && j > 0) best = Math.min(best, cost[i - 1][j - 1]);
        cost[i][j] = grid[i][j] + best;
      }
    }
    return cost[n - 1][m - 1];
  }

  function bruteForceMin(grid, includeDiagonal) {
    var n = grid.length;
    var m = grid[0].length;
    var best = Infinity;
    function walk(i, j, sum) {
      if (i === n - 1 && j === m - 1) {
        if (sum < best) best = sum;
        return;
      }
      if (i + 1 < n) walk(i + 1, j, sum + grid[i + 1][j]);
      if (j + 1 < m) walk(i, j + 1, sum + grid[i][j + 1]);
      if (includeDiagonal && i + 1 < n && j + 1 < m) {
        walk(i + 1, j + 1, sum + grid[i + 1][j + 1]);
      }
    }
    walk(0, 0, grid[0][0]);
    return best;
  }

  function makeGrid(n, m, seed) {
    var value = seed || 7;
    var grid = [];
    for (var i = 0; i < n; i++) {
      var row = [];
      for (var j = 0; j < m; j++) {
        value = (value * 31 + 17) % 97;
        row.push((value % 9) + 1);
      }
      grid.push(row);
    }
    return grid;
  }

  /* --------------------------- вывод --------------------------- */

  function drawMatrix(matrix, container, options) {
    var opts = options || {};
    var box = document.getElementById(container);
    box.innerHTML = "";
    var cell = opts.cell || 46;
    var gap = 4;
    var cols = matrix[0].length;
    var width = cols * (cell + gap);
    var height = matrix.length * (cell + gap);
    var svg = Viz.el("svg", {
      width: width,
      height: height,
      viewBox: "0 0 " + width + " " + height,
    });
    matrix.forEach(function (row, i) {
      row.forEach(function (value, j) {
        var x = j * (cell + gap);
        var y = i * (cell + gap);
        var isMax = i === matrix.length - 1 && j === cols - 1;
        svg.appendChild(
          Viz.el("rect", {
            class: isMax ? "heap-cell-top" : "heap-cell",
            x: x,
            y: y,
            width: cell,
            height: cell,
            rx: 3,
          }),
        );
        svg.appendChild(
          Viz.el(
            "text",
            {
              class: isMax ? "heap-text heap-text-top" : "heap-text",
              x: x + cell / 2,
              y: y + cell / 2 + 4,
            },
            String(value),
          ),
        );
      });
    });
    box.appendChild(svg);
  }

  function renderGrid() {
    var size = parseInt(document.getElementById("grid-size").value, 10) || 5;
    var dp = countPaths(size, size);
    drawMatrix(dp, "grid-box", { cell: 52 });
    var memo = countPathsMemo(size, size);
    Viz.setText(
      document.getElementById("grid-info"),
      "Поле " +
        size +
        " на " +
        size +
        ". Число маршрутов в правый нижний угол: " +
        dp[size - 1][size - 1] +
        ". Рекурсия с мемоизацией даёт тот же ответ: " +
        memo +
        ". Значения растут от левого верхнего угла, каждый угол равен сумме двух соседей сверху и слева.",
    );
  }

  var diagonal = true;

  function renderCost() {
    var size = parseInt(document.getElementById("cost-size").value, 10) || 5;
    var grid = makeGrid(size, size, 11);
    var cost = [];
    for (var i = 0; i < size; i++) {
      cost.push([]);
      for (var j = 0; j < size; j++) cost[i].push(0);
    }
    for (var i = 0; i < size; i++) {
      for (var j = 0; j < size; j++) {
        var best = Infinity;
        if (i === 0 && j === 0) best = 0;
        if (i > 0) best = Math.min(best, cost[i - 1][j]);
        if (j > 0) best = Math.min(best, cost[i][j - 1]);
        if (diagonal && i > 0 && j > 0) best = Math.min(best, cost[i - 1][j - 1]);
        cost[i][j] = grid[i][j] + best;
      }
    }
    drawMatrix(cost, "cost-box", { cell: 52 });

    var answer = minPath(grid, true);
    var brute = bruteForceMin(grid, diagonal);
    Viz.setText(
      document.getElementById("cost-info"),
      "Поле " +
        size +
        " на " +
        size +
        " со случайными весами от 1 до 9. Минимальный вес маршрута: " +
        answer +
        ". Полный перебор всех маршрутов даёт тот же ответ: " +
        brute +
        ". Диагональное движение " +
        (diagonal ? "включено" : "выключено") +
        ".",
    );
  }

  function renderCompare() {
    var n = 8;
    var m = 8;
    var table = countPaths(n, m);
    var rows = [];
    var start = performance.now();
    var tableValue = table[n - 1][m - 1];
    var tableTime = performance.now() - start;

    start = performance.now();
    var memoValue = countPathsMemo(n, m);
    var memoTime = performance.now() - start;

    rows.push(["Таблица, снизу вверх", String(tableValue), tableTime.toFixed(3) + " мс"]);
    rows.push(["Рекурсия с мемоизацией", String(memoValue), memoTime.toFixed(3) + " мс"]);
    rows.push([
      "Совпадают",
      tableValue === memoValue ? "да" : "нет",
      tableValue === memoValue ? "ответы одинаковые" : "расхождение",
    ]);
    Viz.renderTable(
      document.getElementById("compare-table"),
      ["Подход", "Число маршрутов", "Время"],
      rows,
    );
  }

  function renderTasks() {
    var rows = [
      ["Числа Фибоначчи", "мемоизация и таблица", "плюс быстрое удвоение"],
      ["Наибольшая общая подпоследовательность", "мемоизация и таблица", "восстановление ответа"],
      ["Редакционное расстояние", "мемоизация и таблица", "замена, вставка, удаление"],
      ["Рюкзак 0/1", "мемоизация и таблица", "выбор работ под время смены"],
      ["Размен суммы", "мемоизация и таблица", "минимальное число монет"],
      ["Нанесение порядка", "мемоизация и таблица", "порядок по сложности"],
      ["Палиндромное разбиение", "мемоизация и таблица", "минимальное число частей"],
    ];
    Viz.renderTable(
      document.getElementById("tasks-table"),
      ["Задача", "Подходы", "Комментарий"],
      rows,
    );
  }

  document.addEventListener("DOMContentLoaded", function () {
    renderGrid();
    renderCost();
    renderCompare();
    renderTasks();

    document.getElementById("grid-btn").addEventListener("click", renderGrid);
    document.getElementById("cost-btn").addEventListener("click", renderCost);
    document.getElementById("compare-btn").addEventListener("click", renderCompare);

    var diagBtn = document.getElementById("diag-btn");
    function renderDiagBtn() {
      diagBtn.textContent = diagonal
        ? "Диагональ включена"
        : "Диагональ выключена";
      // включённая диагональ подсвечивается, выключенная остаётся бледной
      diagBtn.classList.toggle("is-active", diagonal);
    }
    diagBtn.addEventListener("click", function () {
      diagonal = !diagonal;
      renderDiagBtn();
      renderCost();
    });
    renderDiagBtn();
  });
})();
