"""
Скачивание локальной копии Pyodide для работы страниц без интернета.

Запуск:  python scripts/fetch_pyodide.py

Pyodide это Python, собранный в WebAssembly: он выполняется прямо в браузере
на страницах-заданиях. Копия кладётся в site/assets/pyodide, и страницы,
открытые через локальный сервер, перестают зависеть от интернета.

Файлы тяжёлые, около 13 МБ, поэтому в репозитории их нет: скрипт скачивает
их заново при необходимости.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "site" / "assets" / "pyodide"

VERSION = "0.26.4"
BASE = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"

FILES = [
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
]


def download(name: str) -> None:
    url = BASE + name
    path = TARGET / name
    print(f"  {name} ...", end="", flush=True)
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    path.write_bytes(data)
    print(f" готово, {len(data)} байт")


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    print(f"скачиваю Pyodide {VERSION} в {TARGET}")
    for name in FILES:
        try:
            download(name)
        except Exception as error:  # noqa: BLE001
            print(f"\nошибка при скачивании {name}: {error}")
            sys.exit(1)
    print("\nготово. Чтобы страницы работали офлайн, запустите сервер:")
    print("  cd site && python -m http.server 8000")


if __name__ == "__main__":
    main()
