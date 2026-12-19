"""Проверка отчёта REPORT.md: код-врезки должны совпадать с исходниками,
а блоки вывода - с реальным выводом main.py и unittest.

Отчёт по хеш-таблицам в задании обязателен, поэтому инструмент остаётся
в комплекте. Если файла отчёта нет, скрипт просто сообщает об этом и
ничего не ломает. Создать отчёт заново: python tools/md2docx.py --all
"""

import pathlib
import re

base = pathlib.Path(__file__).parent
report_path = base / "REPORT.md"
if not report_path.exists():
    print("Отчёт REPORT.md не найден. Создать заново: python tools/md2docx.py --all")
    raise SystemExit(0)

report = report_path.read_text(encoding="utf-8")
out = [l.rstrip() for l in (base / "out.txt").read_text(encoding="utf-8").splitlines()]
tests = [l.rstrip() for l in (base / "tests_out.txt").read_text(encoding="utf-8").splitlines()]
sources = {p.name: p.read_text(encoding="utf-8") for p in base.glob("*.py")}

parts = report.split("```")
ok_all = True
for i in range(1, len(parts), 2):
    info, _, content = parts[i].partition("\n")
    info = info.strip()
    if info == "python":
        found = next((name for name, src in sources.items() if content in src), None)
        print(f"code block  -> {found or 'MISMATCH'}")
        ok_all &= found is not None
        continue
    if info == "text":
        print("pseudocode block -> skipped (псевдокод)")
        continue
    lines = [l.rstrip() for l in content.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()
    pos, ok = 0, True
    for line in lines:
        if not line.strip():
            continue
        hit = None
        for s in range(pos, len(out)):
            if out[s] == line:
                hit = s
                break
        if hit is None:
            for s in range(pos, len(tests)):
                if tests[s] == line:
                    hit = s
                    break
        if hit is None:
            print(f"  MISSING: {line!r}")
            ok = False
            break
        pos = hit + 1
    print(f"output block ({len(lines)} lines) -> {'OK' if ok else 'PROBLEM'}")
    ok_all &= ok

text = re.sub(r"```.*?```", "", report, flags=re.S)
text = "\n".join(l for l in text.splitlines() if not l.strip().startswith("|"))
print("prose words:", len(re.findall(r"[^\s]+", text)))
print("total tokens:", len(re.findall(r"[^\s]+", report)))
print("replacement chars:", report.count("\ufffd"))
print("ALL OK" if ok_all else "PROBLEMS FOUND")
