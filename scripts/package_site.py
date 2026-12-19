"""
Сборка архивов со страницами-заданиями.

Запуск:  python scripts/package_site.py

Создаются два файла в корне проекта:

  site-pages.zip    страницы без локальной копии Pyodide (около 110 КБ),
                    Python в браузере берётся из сети, страницы открываются
                    двойным щелчком;

  site-offline.zip  страницы вместе с локальной копией Pyodide (около 6 МБ),
                    страницы работают без интернета через локальный сервер.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
PYODIDE = SITE / "assets" / "pyodide"

PAGE_ARCHIVE = ROOT / "site-pages.zip"
OFFLINE_ARCHIVE = ROOT / "site-offline.zip"


def add_tree(archive: zipfile.ZipFile, root: Path, skip: set[Path] | None = None) -> None:
    """Добавить в архив все файлы папки с относительными путями."""
    skip = skip or set()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(path.is_relative_to(item) for item in skip):
            continue
        archive.write(path, path.relative_to(root))


def build_pages() -> None:
    with zipfile.ZipFile(PAGE_ARCHIVE, "w", zipfile.ZIP_DEFLATED) as archive:
        add_tree(archive, SITE, skip={PYODIDE})


def build_offline() -> None:
    if not PYODIDE.exists():
        print("нет локальной копии Pyodide, пропускаю site-offline.zip")
        print("скачать её можно так:")
        print(
            "  python scripts/fetch_pyodide.py"
        )
        return
    with zipfile.ZipFile(OFFLINE_ARCHIVE, "w", zipfile.ZIP_DEFLATED) as archive:
        add_tree(archive, SITE)


def main() -> None:
    if not SITE.exists():
        print("нет папки site")
        return

    build_pages()
    print(f"собран {PAGE_ARCHIVE.name}: {PAGE_ARCHIVE.stat().st_size} байт")

    build_offline()
    if OFFLINE_ARCHIVE.exists():
        print(f"собран {OFFLINE_ARCHIVE.name}: {OFFLINE_ARCHIVE.stat().st_size} байт")

    print("\nпапка site:", SITE)


if __name__ == "__main__":
    main()
