/* Запуск Python прямо в странице через Pyodide (Python в WebAssembly).
   Исходники задания встроены в страницу как блоки
   <script type="text/x-python" data-file="01_dispatcher/main.py" data-name="main.py">,
   поэтому страница работает даже когда открыта с диска (file://), где
   нельзя забирать файлы запросом. */

(function (global) {
  "use strict";

  var PYODIDE_LOCAL = "assets/pyodide/";
  var PYODIDE_CDN = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
  var VERSION = "0.26.4";

  var instance = null;
  var loading = null;

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = function () {
        reject(new Error("не загрузился " + src));
      };
      document.head.appendChild(script);
    });
  }

  /* Сначала пробуем локальную копию, при неудаче берём из сети. */
  function loadPyodide() {
    if (instance) return Promise.resolve(instance);
    if (loading) return loading;

    loading = (async function () {
      // при открытии с диска браузер не даёт забрать локальный wasm,
      // поэтому сразу берём сборку из сети
      var sources =
        global.location.protocol === "file:"
          ? [PYODIDE_CDN]
          : [PYODIDE_LOCAL, PYODIDE_CDN];
      var lastError = null;
      for (var i = 0; i < sources.length; i++) {
        try {
          await loadScript(sources[i] + "pyodide.js");
          if (typeof global.loadPyodide !== "function") {
            throw new Error("загрузчик pyodide не найден");
          }
          instance = await global.loadPyodide({ indexURL: sources[i] });
          return instance;
        } catch (error) {
          lastError = error;
        }
      }
      throw lastError || new Error("Pyodide недоступен");
    })();

    return loading;
  }

  /* Исходники, встроенные в страницу: ключ набора, имя файла, код. */
  function embeddedSources() {
    var nodes = document.querySelectorAll('script[type="text/x-python"]');
    var files = [];
    for (var i = 0; i < nodes.length; i++) {
      files.push({
        key: nodes[i].getAttribute("data-file") || "",
        name: nodes[i].getAttribute("data-name") || "unknown.py",
        code: nodes[i].textContent,
      });
    }
    return files;
  }

  /* Файлы набора: по ключу, например "01_dispatcher/". */
  function sourcesOf(key) {
    return embeddedSources().filter(function (file) {
      return file.key.indexOf(key + "/") === 0;
    });
  }

  /*
   * Запустить main.py и показать вывод.
   * options: { out, status, entry, key }
   */
  async function run(options) {
    var out = options.out;
    var status = options.status;
    var entry = options.entry || "main.py";
    var key = options.key || "";

    out.textContent = "";
    status.textContent = "Загрузка Python...";
    status.className = "run-status";

    var pyodide;
    try {
      pyodide = await loadPyodide();
    } catch (error) {
      status.textContent =
        "Python не загрузился: " +
        error.message +
        ". Проверьте папку assets/pyodide или подключение к сети.";
      status.className = "run-status run-status--error";
      return;
    }

    status.textContent = "Запуск " + entry + "...";

    var buffer = "";
    pyodide.setStdout({
      batched: function (text) {
        buffer += text;
        out.textContent = buffer;
      },
    });
    pyodide.setStderr({
      batched: function (text) {
        buffer += text;
        out.textContent = buffer;
      },
    });

    try {
      var sources = key ? sourcesOf(key) : embeddedSources();
      sources.forEach(function (file) {
        pyodide.FS.writeFile(file.name, file.code);
      });
      await pyodide.runPythonAsync(
        "import runpy\nrunpy.run_path(" +
          JSON.stringify(entry) +
          ', run_name="__main__")\n',
      );
      status.textContent =
        "Выполнено. Файлов в наборе: " +
        sources.length +
        ", входной файл: " +
        entry +
        ".";
      status.className = "run-status run-status--ok";
    } catch (error) {
      status.textContent = "Ошибка выполнения: " + error.message;
      status.className = "run-status run-status--error";
      if (!buffer) out.textContent = error.message;
    }
  }

  /* Кнопка запуска: элемент с data-run запускает свой набор файлов. */
  function bind() {
    var buttons = document.querySelectorAll("[data-run]");
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener("click", function () {
        var scope = button.closest("[data-run-scope]") || document;
        var key = button.getAttribute("data-run-key") || "";
        var out =
          scope.querySelector('[data-run-out][data-run-key="' + key + '"]') ||
          scope.querySelector("[data-run-out]");
        var status =
          scope.querySelector('[data-run-status][data-run-key="' + key + '"]') ||
          scope.querySelector("[data-run-status]");
        run({
          out: out,
          status: status,
          entry: button.getAttribute("data-run"),
          key: key,
        });
      });
    });
  }

  global.Runner = {
    loadPyodide: loadPyodide,
    embeddedSources: embeddedSources,
    sourcesOf: sourcesOf,
    run: run,
    bind: bind,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
})(window);
