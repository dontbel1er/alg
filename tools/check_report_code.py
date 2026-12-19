"""Проверка отчётов: все ли фрагменты кода из REPORT.md реально есть в исходниках.

Использование:
    python tools/check_report_code.py            # проверить все REPORT.md
    python tools/check_report_code.py 01_dispatcher/REPORT.md

Для каждого блока ```python в отчёте проверяется, что каждая непустая строка
блока встречается в исходных .py-файлах соответствующей папки.
Возвращает код 0, если расхождений нет, и 1 иначе.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List

CODE_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)


def source_lines(folder: Path) -> List[str]:
    """Все строки исходных .py-файлов папки (без пустых)."""
    lines: List[str] = []
    for path in sorted(folder.glob("*.py")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            stripped = raw.strip()
            if stripped:
                lines.append(stripped)
    return lines


def check_report(report: Path) -> List[str]:
    """Проверить один отчёт; вернуть список расхождений."""
    folder = report.parent
    available = set(source_lines(folder))
    problems: List[str] = []
    text = report.read_text(encoding="utf-8")
    for index, block in enumerate(CODE_BLOCK.findall(text), start=1):
        for raw in block.splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped not in available:
                problems.append(
                    f"{report.name}: блок кода #{index}: строка не найдена в исходниках -> {stripped[:90]}"
                )
    return problems


def main(argv: List[str]) -> int:
    """Точка входа."""
    root = Path(__file__).resolve().parent.parent
    if argv:
        reports = [Path(a).resolve() for a in argv]
    else:
        reports = sorted(root.glob("*/REPORT.md"))
    if not reports:
        print("Отчёты REPORT.md не найдены")
        return 0
    all_problems: List[str] = []
    for report in reports:
        problems = check_report(report)
        all_problems.extend(problems)
        status = "OK" if not problems else f"расхождений: {len(problems)}"
        print(f"{report.parent.name}/{report.name}: {status}")
    for problem in all_problems:
        print("  -", problem)
    return 1 if all_problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
