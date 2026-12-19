/* Страница «Реестр оборудования»: хеш-функции, метод цепочек,
   открытая адресация с тремя стратегиями пробирования, удаление
   и рехеширование. Реализация повторяет код на Python из папки
   02_equipment_registry. */

(function () {
  "use strict";

  var ITEMS = [
    { id: 26, name: "Проектор", room: "A-201", status: "Свободно" },
    { id: 39, name: "3D-принтер", room: "A-305", status: "Обслуживание" },
    { id: 52, name: "Осциллограф", room: "B-214", status: "Свободно" },
    { id: 14, name: "Ноутбук", room: "A-108", status: "Выдано" },
    { id: 27, name: "Маршрутизатор", room: "B-214", status: "Свободно" },
    { id: 40, name: "Набор микроконтроллеров", room: "A-305", status: "Выдано" },
    { id: 16, name: "Веб-камера", room: "A-108", status: "Свободно" },
    { id: 29, name: "Графический планшет", room: "A-201", status: "Обслуживание" },
    { id: 42, name: "Лазерный принтер", room: "A-108", status: "Свободно" },
  ];

  /* --------------------------- хеш-функции --------------------------- */

  function simpleHash(key, size) {
    return key % size;
  }

  function knuthHash(key, size) {
    var golden = 0.6180339887;
    return Math.floor((key * golden) % 1 * size);
  }

  function mixHash(key, size) {
    var h = key >>> 0;
    h = (h ^ (h >>> 16)) >>> 0;
    h = Math.imul(h, 2246822507) >>> 0;
    h = (h ^ (h >>> 13)) >>> 0;
    h = Math.imul(h, 3266489909) >>> 0;
    h = (h ^ (h >>> 16)) >>> 0;
    return h % size;
  }

  var HASHES = {
    simple: simpleHash,
    knuth: knuthHash,
    mix: mixHash,
  };

  /* --------------------------- хеш-таблица --------------------------- */

  function ChainingTable(size, hashName) {
    this.size = size;
    this.hash = HASHES[hashName || "mix"];
    this.buckets = [];
    this.items = [];
    this.collisions = 0;
    this.comparisons = 0;
    for (var i = 0; i < size; i++) this.buckets.push([]);
  }

  ChainingTable.prototype.insert = function (item) {
    var index = this.hash(item.id, this.size);
    var bucket = this.buckets[index];
    for (var i = 0; i < bucket.length; i++) {
      this.comparisons++;
      if (bucket[i].id === item.id) {
        bucket[i] = item;
        return false;
      }
    }
    if (bucket.length) this.collisions++;
    bucket.push(item);
    this.items.push(item);
    return true;
  };

  ChainingTable.prototype.search = function (key) {
    var index = this.hash(key, this.size);
    var bucket = this.buckets[index];
    for (var i = 0; i < bucket.length; i++) {
      this.comparisons++;
      if (bucket[i].id === key) return bucket[i];
    }
    return null;
  };

  ChainingTable.prototype.remove = function (key) {
    var index = this.hash(key, this.size);
    var bucket = this.buckets[index];
    for (var i = 0; i < bucket.length; i++) {
      if (bucket[i].id === key) {
        bucket.splice(i, 1);
        this.items = this.items.filter(function (x) {
          return x.id !== key;
        });
        return true;
      }
    }
    return false;
  };

  ChainingTable.prototype.resize = function (newSize) {
    var all = this.items.slice();
    this.size = newSize;
    this.buckets = [];
    for (var i = 0; i < newSize; i++) this.buckets.push([]);
    this.items = [];
    this.collisions = 0;
    all.forEach(this.insert, this);
  };

  var TOMBSTONE = { tombstone: true };

  function OpenTable(size, probe, hashName) {
    this.size = size;
    this.probe = probe || "linear";
    this.hash = HASHES[hashName || "mix"];
    this.table = [];
    this.items = [];
    this.probes = 0;
    for (var i = 0; i < size; i++) this.table.push(null);
  }

  OpenTable.prototype.secondHash = function (key) {
    var step = mixHash(key, this.size - 1) % (this.size - 1) + 1;
    return step;
  };

  OpenTable.prototype.index = function (key, attempt) {
    var base = this.hash(key, this.size);
    if (this.probe === "linear") return (base + attempt) % this.size;
    if (this.probe === "quadratic") return (base + attempt * attempt) % this.size;
    return (base + attempt * this.secondHash(key)) % this.size;
  };

  OpenTable.prototype.insert = function (item) {
    for (var attempt = 0; attempt < this.size; attempt++) {
      var index = this.index(item.id, attempt);
      this.probes++;
      var cell = this.table[index];
      if (cell === null) {
        this.table[index] = item;
        this.items.push(item);
        return true;
      }
      if (cell === TOMBSTONE) {
        this.table[index] = item;
        this.items.push(item);
        return true;
      }
      if (cell.id === item.id) {
        this.table[index] = item;
        return false;
      }
    }
    return false;
  };

  OpenTable.prototype.search = function (key) {
    for (var attempt = 0; attempt < this.size; attempt++) {
      var index = this.index(key, attempt);
      this.probes++;
      var cell = this.table[index];
      if (cell === null) return null;
      if (cell !== TOMBSTONE && cell.id === key) return cell;
    }
    return null;
  };

  OpenTable.prototype.remove = function (key) {
    for (var attempt = 0; attempt < this.size; attempt++) {
      var index = this.index(key, attempt);
      var cell = this.table[index];
      if (cell === null) return false;
      if (cell !== TOMBSTONE && cell.id === key) {
        this.table[index] = TOMBSTONE;
        this.items = this.items.filter(function (x) {
          return x.id !== key;
        });
        return true;
      }
    }
    return false;
  };

  /* --------------------------- вывод --------------------------- */

  function drawBuckets(table, container, dark) {
    var box = document.getElementById(container);
    box.innerHTML = "";
    var width = 1000;
    var cellW = Math.floor((width - 40) / table.buckets.length);
    var svg = Viz.el("svg", {
      width: width,
      height: 150,
      viewBox: "0 0 " + width + " 150",
    });
    table.buckets.forEach(function (bucket, index) {
      var x = 20 + index * cellW;
      var y = 16;
      var height = 34 + bucket.length * 18;
      svg.appendChild(
        Viz.el("rect", {
          class: bucket.length > 1 ? "bucket-top" : "bucket",
          x: x,
          y: y,
          width: cellW - 6,
          height: height,
        }),
      );
      svg.appendChild(
        Viz.el(
          "text",
          { class: "bucket-label", x: x + 4, y: y + 13 },
          "б" + index,
        ),
      );
      bucket.forEach(function (item, row) {
        svg.appendChild(
          Viz.el(
            "text",
            { class: "bucket-item", x: x + 4, y: y + 32 + row * 18 },
            item.id + " " + item.name,
          ),
        );
      });
    });
    box.appendChild(svg);
  }

  function drawOpenTable(table, container) {
    var box = document.getElementById(container);
    box.innerHTML = "";
    var width = 1000;
    var cell = 54;
    var gap = 6;
    var perRow = Math.floor(width / (cell + gap));
    var rows = Math.ceil(table.table.length / perRow);
    var svg = Viz.el("svg", {
      width: width,
      height: rows * (cell + gap),
      viewBox: "0 0 " + width + " " + rows * (cell + gap),
    });
    table.table.forEach(function (value, index) {
      var row = Math.floor(index / perRow);
      var col = index % perRow;
      var x = col * (cell + gap);
      var y = row * (cell + gap);
      var isEmpty = value === null;
      var isTomb = value === TOMBSTONE;
      svg.appendChild(
        Viz.el("rect", {
          class: isEmpty ? "heap-cell" : "heap-cell-top",
          x: x,
          y: y,
          width: cell,
          height: cell,
          rx: 3,
          opacity: isTomb ? 0.4 : 1,
        }),
      );
      var text = isEmpty ? "" : isTomb ? "метка" : String(value.id);
      svg.appendChild(
        Viz.el(
          "text",
          {
            class: isEmpty || isTomb ? "heap-text" : "heap-text heap-text-top",
            x: x + cell / 2,
            y: y + cell / 2 + 4,
          },
          text,
        ),
      );
    });
    box.appendChild(svg);
  }

  function renderItems() {
    Viz.renderTable(
      document.getElementById("items-table"),
      ["id", "Наименование", "Аудитория", "Состояние"],
      ITEMS.map(function (item) {
        return [
          String(item.id),
          item.name,
          item.room,
          item.status,
        ];
      }),
    );
  }

  function renderHashTable() {
    var size = parseInt(document.getElementById("hash-size").value, 10) || 13;
    var rows = ITEMS.map(function (item) {
      return [
        String(item.id),
        String(simpleHash(item.id, size)),
        String(knuthHash(item.id, size)),
        String(mixHash(item.id, size)),
      ];
    });
    Viz.renderTable(
      document.getElementById("hash-table"),
      ["id", "simple", "knuth", "mix"],
      rows,
    );

    var counts = { simple: 0, knuth: 0, mix: 0 };
    var chains = { simple: 0, knuth: 0, mix: 0 };
    Object.keys(counts).forEach(function (name) {
      var used = {};
      ITEMS.forEach(function (item) {
        var index = HASHES[name](item.id, size);
        used[index] = true;
      });
      counts[name] = Object.keys(used).length;
      var max = 0;
      Object.keys(used).forEach(function (key) {
        var bucket = ITEMS.filter(function (item) {
          return HASHES[name](item.id, size) === Number(key);
        });
        if (bucket.length > max) max = bucket.length;
      });
      chains[name] = max;
    });

    Viz.setText(
      document.getElementById("hash-info"),
      "Таблица из " +
        size +
        " бакетов. Занятых бакетов: simple " +
        counts.simple +
        ", knuth " +
        counts.knuth +
        ", mix " +
        counts.mix +
        ". Максимальная длина цепочки: simple " +
        chains.simple +
        ", knuth " +
        chains.knuth +
        ", mix " +
        chains.mix +
        ".",
    );
  }

  var chainTable = null;
  function renderChain() {
    var size = parseInt(document.getElementById("chain-size").value, 10) || 8;
    chainTable = new ChainingTable(size, "simple");
    ITEMS.forEach(function (item) {
      chainTable.insert(item);
    });
    drawBuckets(chainTable, "chain-box");
    var longest = 0;
    chainTable.buckets.forEach(function (bucket) {
      if (bucket.length > longest) longest = bucket.length;
    });
    Viz.setText(
      document.getElementById("chain-info"),
      "Записей " +
        chainTable.items.length +
        ", бакетов " +
        chainTable.size +
        ". Коллизий хеш-адресов: " +
        chainTable.collisions +
        ". Сравнений ключей: " +
        chainTable.comparisons +
        ". Максимальная длина цепочки: " +
        longest +
        ".",
    );
  }

  var probeTable = null;
  function renderProbe(probe) {
    probeTable = new OpenTable(13, probe, "simple");
    ITEMS.forEach(function (item) {
      probeTable.insert(item);
    });
    drawOpenTable(probeTable, "probe-box");
    var names = {
      linear: "Линейное пробирование",
      quadratic: "Квадратичное пробирование",
      double: "Двойное хеширование",
    };
    Viz.setText(
      document.getElementById("probe-info"),
      names[probe] +
        ": позиций " +
        probeTable.size +
        ", записей " +
        probeTable.items.length +
        ", проб при вставке " +
        probeTable.probes +
        ". Проба: " +
        probeTable.index(ITEMS[0].id, 0) +
        " для ключа " +
        ITEMS[0].id +
        ".",
    );
  }

  var opsTable = null;
  function renderOps() {
    opsTable = new OpenTable(13, "linear", "simple");
    ITEMS.forEach(function (item) {
      opsTable.insert(item);
    });
    drawOpenTable(opsTable, "ops-box");
    Viz.setText(
      document.getElementById("ops-info"),
      "Таблица из 13 позиций, записей " +
        opsTable.items.length +
        ". Удаление и рехеширование показаны кнопками выше.",
    );
  }

  document.addEventListener("DOMContentLoaded", function () {
    renderItems();
    renderHashTable();
    renderChain();
    renderProbe("linear");
    renderOps();

    document.getElementById("hash-btn").addEventListener("click", renderHashTable);
    document.getElementById("chain-btn").addEventListener("click", renderChain);

    var probeButtons = document.querySelectorAll("[data-probe]");
    Array.prototype.forEach.call(probeButtons, function (button) {
      button.addEventListener("click", function () {
        Viz.setActive(probeButtons, button);
        renderProbe(button.getAttribute("data-probe"));
      });
    });
    Viz.setActive(probeButtons, probeButtons[0]);

    var opsButtons = document.querySelectorAll("[data-ops]");
    Array.prototype.forEach.call(opsButtons, function (button) {
      button.addEventListener("click", function () {
        Viz.setActive(opsButtons, button);
      });
    });

    document.getElementById("remove-btn").addEventListener("click", function () {
      var ok = opsTable.remove(16);
      drawOpenTable(opsTable, "ops-box");
      Viz.setText(
        document.getElementById("ops-info"),
        "Удаление записи с номером 16: " +
          (ok ? "удалено, на её месте метка удаления" : "не найдена") +
          ". Проб " +
          opsTable.probes +
          ". Записей осталось " +
          opsTable.items.length +
          ".",
      );
    });

    document.getElementById("grow-btn").addEventListener("click", function () {
      var old = opsTable.size;
      opsTable.size = old * 2;
      var all = opsTable.items.slice();
      opsTable.table = [];
      for (var i = 0; i < opsTable.size; i++) opsTable.table.push(null);
      all.forEach(function (item) {
        opsTable.insert(item);
      });
      drawOpenTable(opsTable, "ops-box");
      Viz.setText(
        document.getElementById("ops-info"),
        "Таблица увеличена с " +
          old +
          " до " +
          opsTable.size +
          " позиций, все хеш-адреса пересчитаны. Записей " +
          opsTable.items.length +
          ".",
      );
    });

    document.getElementById("reset-btn").addEventListener("click", function () {
      Viz.setActive(opsButtons, null);
      renderOps();
    });
  });
})();
