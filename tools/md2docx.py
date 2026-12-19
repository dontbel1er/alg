"""Конвертер отчётов из Markdown (.md) в Word (.docx).

Использование:
    python tools/md2docx.py 01_dispatcher/REPORT.md
    python tools/md2docx.py --all          # все REPORT.md в подпапках

Поддерживаются: заголовки (#..###), абзацы, маркированные и нумерованные списки,
таблицы (pipe-таблицы), блоки кода (```), цитаты (>) и встроенное форматирование
(`код`, **жирный**, *курсив*).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INLINE_PATTERN = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)")


def set_code_shading(paragraph) -> None:
    """Залить абзац светло-серым фоном (оформление блоков кода)."""
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), "F2F2F2")
    paragraph._p.get_or_add_pPr().append(shading)


def add_inline(paragraph, text: str) -> None:
    """Разобрать встроенное форматирование и добавить runs в абзац."""
    for part in INLINE_PATTERN.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(10)
        elif part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def add_code_block(doc: Document, lines: List[str]) -> None:
    """Добавить блок кода моноширинным шрифтом с заливкой."""
    for line in lines:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.left_indent = Cm(0.5)
        run = paragraph.add_run(line if line.strip() else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        set_code_shading(paragraph)
    doc.add_paragraph()


def add_table(doc: Document, rows: List[List[str]]) -> None:
    """Добавить таблицу из списка строк (первая строка - заголовок)."""
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    for row_index, row in enumerate(rows):
        for col_index, cell_text in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = ""
            paragraph = cell.paragraphs[0]
            add_inline(paragraph, cell_text.strip())
            for run in paragraph.runs:
                run.font.size = Pt(10)
                if row_index == 0:
                    run.bold = True
    doc.add_paragraph()


def parse_table_row(line: str) -> List[str]:
    """Разобрать строку pipe-таблицы на ячейки."""
    cells = line.strip().strip("|").split("|")
    return [cell.strip() for cell in cells]


def is_separator(line: str) -> bool:
    """Проверить, что строка - разделитель таблицы (|---|---|)."""
    stripped = line.strip().strip("|").replace(" ", "")
    return bool(stripped) and set(stripped) <= set(":-|")


def convert(md_path: Path, docx_path: Optional[Path] = None) -> Path:
    """Сконвертировать Markdown-файл в .docx."""
    docx_path = docx_path or md_path.with_suffix(".docx")
    text = md_path.read_text(encoding="utf-8")

    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        # Блок кода
        if stripped.startswith("```"):
            index += 1
            code_lines: List[str] = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1
            add_code_block(doc, code_lines)
            continue

        # Таблица
        if stripped.startswith("|") and index + 1 < len(lines) and is_separator(lines[index + 1]):
            rows = [parse_table_row(line)]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(parse_table_row(lines[index]))
                index += 1
            add_table(doc, rows)
            continue

        # Заголовки
        if stripped.startswith("###"):
            paragraph = doc.add_heading(level=3)
            add_inline(paragraph, stripped.lstrip("#").strip())
            index += 1
            continue
        if stripped.startswith("##"):
            paragraph = doc.add_heading(level=2)
            add_inline(paragraph, stripped.lstrip("#").strip())
            index += 1
            continue
        if stripped.startswith("#"):
            paragraph = doc.add_heading(level=1)
            add_inline(paragraph, stripped.lstrip("#").strip())
            index += 1
            continue

        # Списки
        bullet = re.match(r"^[-*]\s+(.*)$", stripped)
        numbered = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if bullet:
            paragraph = doc.add_paragraph(style="List Bullet")
            paragraph.paragraph_format.first_line_indent = Cm(0)
            add_inline(paragraph, bullet.group(1))
            index += 1
            continue
        if numbered:
            paragraph = doc.add_paragraph(style="List Number")
            paragraph.paragraph_format.first_line_indent = Cm(0)
            add_inline(paragraph, numbered.group(1))
            index += 1
            continue

        # Цитата
        if stripped.startswith(">"):
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(1)
            paragraph.paragraph_format.first_line_indent = Cm(0)
            add_inline(paragraph, stripped.lstrip("> ").strip())
            for run in paragraph.runs:
                run.italic = True
            index += 1
            continue

        # Горизонтальный разделитель
        if stripped in ("---", "***", "___"):
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.add_run("-" * 40).font.color.rgb = RGBColor(0x99, 0x99, 0x99)
            index += 1
            continue

        # Обычный абзац
        if stripped:
            paragraph = doc.add_paragraph()
            add_inline(paragraph, stripped)
        index += 1

    doc.save(str(docx_path))
    return docx_path


def main(argv: List[str]) -> int:
    """Точка входа."""
    root = Path(__file__).resolve().parent.parent
    if not argv:
        print("Укажите файл REPORT.md или ключ --all")
        return 1
    if argv[0] == "--all":
        targets = sorted(root.glob("*/REPORT.md"))
    else:
        targets = [Path(argv[0]).resolve()]
    for target in targets:
        if not target.exists():
            print(f"Файл не найден: {target}")
            continue
        out = convert(target)
        print(f"{target.name}: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
