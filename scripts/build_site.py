"""
Сборка страниц-заданий: встраивает исходники Python и блок запуска.

Запуск:  python scripts/build_site.py

Скрипт берёт готовые HTML-страницы из папки site, встраивает в них
исходники задания как блоки <script type="text/x-python"> и добавляет
блок «Запуск программы» с кнопкой, которая выполняет код прямо в
браузере через Pyodide.

Встраивание исходников нужно потому, что страницы открываются с диска
(file://), а оттуда нельзя забрать файлы запросом: браузер запрещает
такие запросы.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

# страница: (папка задания, файлы, подпись кнопки)
PAGES = {
    "dispatcher.html": {
        "folder": "01_dispatcher",
        "files": ["model.py", "bst.py", "heap.py", "main.py"],
        "label": "Запустить main.py",
        "note": "Дерево поиска, куча и сортировка из папки 01_dispatcher.",
    },
    "registry.html": {
        "folder": "02_equipment_registry",
        "files": ["model.py", "hash_functions.py", "hash_table.py", "main.py"],
        "label": "Запустить main.py",
        "note": "Хеш-функции, метод цепочек и открытая адресация из папки 02_equipment_registry.",
    },
    "graphs.html": {
        "folder": "03_campus_graphs",
        "files": ["model.py", "graph.py", "main.py"],
        "label": "Запустить main.py",
        "note": "Граф кампуса со всеми алгоритмами из папки 03_campus_graphs.",
    },
    "dynamic.html": {
        "folder": "04_dynamic_programming",
        "files": [
            "dp_common.py",
            "memoization.py",
            "tabulation.py",
            "compare.py",
            "main.py",
        ],
        "label": "Запустить задачи по динамике",
        "note": "Семь классических задач с обоими подходами из папки 04_dynamic_programming.",
        "extra": {
            "folder": "05_grid_dp_tasks",
            "files": ["task2_paths.py", "task3_min_path.py", "main.py"],
            "label": "Запустить задачи с клеточным полем",
            "note": "Число маршрутов и маршрут минимального веса из папки 05_grid_dp_tasks.",
        },
    },
}

BLOCK_START = "<!-- run-block -->"
BLOCK_END = "<!-- /run-block -->"


def escape_code(code: str) -> str:
    """Экранируем закрывающий тег, чтобы код не разорвал страницу."""
    return code.replace("</script", "<\\/script")


def sources_html(folder: str, files: list[str]) -> str:
    """Блоки с исходниками задания."""
    parts: list[str] = []
    for name in files:
        path = ROOT / folder / name
        if not path.exists():
            print(f"    нет файла: {folder}/{name}")
            continue
        code = path.read_text(encoding="utf-8")
        parts.append(
            f'<script type="text/x-python" data-file="{folder}/{name}" '
            f'data-name="{name}">\n{escape_code(code)}\n</script>'
        )
    return "\n".join(parts)


def run_block(
    folder: str,
    files: list[str],
    label: str,
    note: str,
    key: str,
) -> str:
    """Блок запуска: кнопка, статус и терминал вывода."""
    chips = "\n".join(
        f'          <span class="chip">{folder}/{name}</span>' for name in files
    )
    return f"""    <section class="band band-rounded" data-run-scope="{key}">
      <div class="container">
        <div class="section-head">
          <div>
            <span class="tag">Запуск</span>
            <h2 style="margin-top: 16px">Программа целиком</h2>
          </div>
          <p class="lead">{note} Кнопка выполняет настоящий Python из исходников
            задания прямо в браузере: те же файлы, что лежат в папке.</p>
        </div>
        <div class="btn-row" style="margin-bottom: 16px">
          <button class="btn" type="button" data-run="main.py" data-run-key="{key}">
            {label}
          </button>
        </div>
        <p class="run-status" data-run-status data-run-key="{key}">
          Python загрузится при первом запуске.
        </p>
        <div class="run-term">
          <pre data-run-out data-run-key="{key}"></pre>
        </div>
        <div class="chip-row" style="margin-top: 16px">
{chips}
        </div>
      </div>
    </section>
"""


def build() -> None:
    for page, spec in PAGES.items():
        path = SITE / page
        if not path.exists():
            print(f"нет страницы: {page}")
            continue

        html = path.read_text(encoding="utf-8")

        # убираем прежний блок запуска
        html = re.sub(
            re.escape(BLOCK_START) + r".*?" + re.escape(BLOCK_END) + r"\n?",
            "",
            html,
            flags=re.DOTALL,
        )

        # собираем новый блок
        blocks = [
            run_block(
                spec["folder"],
                spec["files"],
                spec["label"],
                spec["note"],
                spec["folder"],
            )
        ]
        extra = spec.get("extra")
        if extra:
            blocks.append(
                run_block(
                    extra["folder"],
                    extra["files"],
                    extra["label"],
                    extra["note"],
                    extra["folder"],
                )
            )

        sources = sources_html(spec["folder"], spec["files"])
        if extra:
            sources += "\n" + sources_html(extra["folder"], extra["files"])

        block = (
            BLOCK_START
            + "\n"
            + "\n".join(blocks)
            + "\n"
            + sources
            + "\n"
            + BLOCK_END
            + "\n\n"
        )

        # вставляем блок перед подвалом
        if '<footer class="footer">' in html:
            html = html.replace(
                '<footer class="footer">',
                block + '    <footer class="footer">',
                1,
            )
        else:
            html = html.replace("</body>", block + "</body>", 1)

        # подключаем раннер
        if 'assets/runner.js' not in html:
            html = html.replace(
                "</body>",
                '    <script src="assets/runner.js"></script>\n  </body>',
                1,
            )

        path.write_text(html, encoding="utf-8")
        print(f"обновлено: {page}")


if __name__ == "__main__":
    build()
