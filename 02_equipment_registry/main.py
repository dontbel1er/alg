"""Демонстрационная программа задания «Реестр оборудования».

Запуск:  python main.py

Сценарий:
    1. предметная область и демонстрационные данные;
    2. сравнение хеш-функций (простая, Кнута, Моррона);
    3. коллизии хеш-адресов на малой таблице;
    4. закрытая адресация = метод цепочек: вставка, поиск, удаление, resize;
    5. открытая адресация: линейное, квадратичное пробирование и двойное
       хеширование - сравнение числа проб;
    6. удаление через tombstone и его влияние на длину цепочек пробирования;
    7. рехеширование (resize) для обеих таблиц;
    8. влияние коэффициента заполнения на число проб;
    9. сводка по сложностям.
"""

from __future__ import annotations

import random
import sys

from hash_functions import HASH_FUNCTIONS, djb2, hash_key, sdbm
from hash_table import ChainingHashTable, OpenAddressingHashTable
from model import Equipment, STATUS_ISSUED, STATUS_OK, STATUS_REPAIR, make_sample_equipment

if hasattr(sys.stdout, "reconfigure"):  # единая кодировка вывода на Windows
    sys.stdout.reconfigure(encoding="utf-8")


def title(text: str) -> None:
    """Печать заголовка раздела."""
    print()
    print("=" * 78)
    print(text)
    print("=" * 78)


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Печать таблицы в текстовом виде с выравниванием колонок."""
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    print("    " + "  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("    " + "  ".join("-" * width for width in widths))
    for row in rows:
        print("    " + "  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)))


# ---------------------------------------------------------------------------
# 1. Предметная область
# ---------------------------------------------------------------------------

def show_domain(sample: list[Equipment]) -> None:
    """Шаг 1. Демонстрационные записи реестра."""
    title("1. ПРЕДМЕТНАЯ ОБЛАСТЬ: РЕЕСТР УЧЕБНОГО ОБОРУДОВАНИЯ")
    print("    Запись реестра: id (инвентарный номер, КЛЮЧ), name, room, status.")
    print(f"    Всего записей в демонстрационном наборе: {len(sample)}")
    print("    Инвентарные номера идут не по порядку - коллизии неизбежны.")
    print()
    rows = [[str(item.id), item.name, item.room, item.status] for item in sample]
    print_table(["id", "name", "room", "status"], rows)


# ---------------------------------------------------------------------------
# 2. Хеш-функции
# ---------------------------------------------------------------------------

def show_hash_functions(sample: list[Equipment]) -> None:
    """Шаг 2. Сравнение хеш-функций для целочисленного ключа."""
    title("2. ХЕШ-ФУНКЦИИ ДЛЯ ЦЕЛОЧИСЛЕННОГО КЛЮЧА")
    size = 13  # начальный размер таблицы по заданию
    print(f"    Размер таблицы m = {size}. Для каждого ключа показаны адреса бакетов.")
    print()
    rows: list[list[str]] = []
    for item in sample:
        rows.append(
            [
                str(item.id),
                str(hash_key(item.id, size, "simple")),
                str(hash_key(item.id, size, "knuth")),
                str(hash_key(item.id, size, "mix")),
            ]
        )
    print_table(["id", "simple", "knuth", "mix"], rows)

    print()
    print(f"    Сводка по распределению ключей (таблица из {size} бакетов):")
    ids = [item.id for item in sample]
    rows = []
    for name in ("simple", "knuth", "mix"):
        buckets: dict[int, int] = {}
        for key in ids:
            index = hash_key(key, size, name)
            buckets[index] = buckets.get(index, 0) + 1
        counts = list(buckets.values())
        rows.append(
            [
                name,
                str(len(counts)),
                str(max(counts)),
                f"{sum(counts) / size:.2f}",
            ]
        )
    print_table(["функция", "непустых бакетов", "макс. цепочка", "средняя нагрузка"], rows)

    print()
    print("    Строковые хеш-функции (для отчёта):")
    print(f"      djb2('Ноутбук') = {djb2('Ноутбук')}")
    print(f"      sdbm('Ноутбук') = {sdbm('Ноутбук')}")
    print(f"      djb2('Проектор') = {djb2('Проектор')}")
    print(f"      sdbm('Проектор') = {sdbm('Проектор')}")
    print()
    print("    Вывод: simple_hash даёт заметные кластеры (при m = 13 ключи 26 и 39")
    print("    попадают в бакет 0, ключи 16 и 29 - в бакет 3), улучшенные функции")
    print("    распределяют ключи равномернее. Реестр использует функцию 'mix'")
    print("    (финализатор Моррона).")


# ---------------------------------------------------------------------------
# 3. Коллизии
# ---------------------------------------------------------------------------

def show_collisions(sample: list[Equipment]) -> None:
    """Шаг 3. Коллизии хеш-адресов на малой таблице."""
    title("3. КОЛЛИЗИИ ХЕШ-АДРЕСОВ (МАЛАЯ ТАБЛИЦА m = 8)")
    table = ChainingHashTable(table_size=8, hash_func="simple", max_load_factor=100.0)
    for item in sample:
        table.insert(item)

    print("    Метод цепочек: записи с одинаковым хеш-адресом стоят в одной цепочке бакета.")
    print()
    for index, bucket in enumerate(table.buckets_view()):
        if bucket:
            chain = " -> ".join(f"INV-{item.id:04d}" for item in bucket)
            print(f"      бакет {index}: {chain}   (длина цепочки {len(bucket)})")
        else:
            print(f"      бакет {index}: пусто")
    print()
    stats = table.statistics()
    for key, value in stats.items():
        print(f"      {key}: {value}")
    print()
    print("    Открытая адресация при том же размере: свободная позиция ищется пробированием.")
    open_table = OpenAddressingHashTable(table_size=8, probe="linear", hash_func="simple")
    for item in sample:
        open_table.insert(item)
    print()
    print(f"    Таблица выросла с 8 до {open_table.table_size} позиций: при 8 позициях открытая")
    print("    адресация переполняется (коэффициент заполнения обязан быть меньше 1),")
    print("    тогда как цепочки метода цепочек растут без ограничений.")
    print()
    print_table(
        ["позиция"] + [str(index) for index in range(24)],
        [["содержимое"] + open_table.slots_view()[:24]],
    )
    print(f"    Записей: {open_table.size}, меток удаления: {open_table.tombstones}, "
          f"коэффициент заполнения: {open_table.load_factor:.2f}")


# ---------------------------------------------------------------------------
# 4. Метод цепочек
# ---------------------------------------------------------------------------

def show_chaining(sample: list[Equipment]) -> None:
    """Шаг 4. Закрытая адресация: метод цепочек."""
    title("4. ЗАКРЫТАЯ АДРЕСАЦИЯ = МЕТОД ЦЕПОЧЕК")
    table = ChainingHashTable(table_size=13, hash_func="mix", max_load_factor=1.5)
    for item in sample:
        table.insert(item)

    print(f"    Вставка {len(sample)} записей в таблицу с 13 бакетами (хеш-функция 'mix',")
    print("    порог заполнения 1.5 - таблица не увеличивается):")
    for index, bucket in enumerate(table.buckets_view()):
        if bucket:
            chain = " -> ".join(f"INV-{item.id:04d}" for item in bucket)
            print(f"      бакет {index:>2}: {chain}")
    print()
    stats = table.statistics()
    print("    Характеристики таблицы:")
    for key, value in stats.items():
        print(f"      {key}: {value}")
    print()

    print("    Поиск:")
    for key in (26, 52, 39, 999):
        found = table.search(key)
        print(f"      поиск INV-{key:04d}: {'найдено - ' + str(found) if found else 'не найдено'}")
    print()

    print("    Удаление и обновление:")
    removed = table.remove(52)
    print(f"      удаление INV-0052: {'удалено' if removed else 'не найдено'}")
    print(f"      поиск INV-0052 после удаления: {'не найдено' if table.search(52) is None else 'найдено'}")
    updated = table.insert(Equipment(52, "Осциллограф 2", "B-214", STATUS_OK))
    print(f"      повторная вставка INV-0052: {'добавлена как новая' if updated else 'обновлена существующая'}")
    print(f"      поиск INV-0052 после обновления: {table.search(52)}")
    print()

    print("    Увеличение таблицы (рехеширование):")
    print(f"      до resize: бакетов {table.table_size}, записей {table.size}, "
          f"коэффициент заполнения {table.load_factor:.2f}")
    table.resize(table.table_size * 2)
    stats = table.statistics()
    print(f"      после resize: бакетов {table.table_size}, записей {table.size}, "
          f"коэффициент заполнения {table.load_factor:.2f}")
    print(f"      средняя длина цепочки: {stats['средняя длина цепочки']}, "
          f"максимальная: {stats['максимальная длина цепочки']}")
    print(f"      все записи на месте после рехеширования: "
          f"{sorted(item.id for item in table.items()) == sorted(item.id for item in sample)}")


# ---------------------------------------------------------------------------
# 5. Открытая адресация: три стратегии пробирования
# ---------------------------------------------------------------------------

def measure_strategy(sample: list[Equipment], strategy: str, table_size: int) -> dict[str, float]:
    """Измерить число проб для одной стратегии пробирования."""
    table = OpenAddressingHashTable(
        table_size=table_size, probe=strategy, hash_func="mix", max_load_factor=1.0
    )
    start = table.probes
    for item in sample:
        table.insert(item)
    insert_probes = table.probes - start

    start = table.probes
    for item in sample:
        table.search(item.id)
    search_probes = table.probes - start

    start = table.probes
    for absent in range(900_000, 900_000 + len(sample)):
        table.search(absent)
    failed_probes = table.probes - start

    start = table.probes
    for item in sample:
        table.remove(item.id)
    remove_probes = table.probes - start

    count = len(sample)
    return {
        "вставка": insert_probes / count,
        "поиск успешный": search_probes / count,
        "поиск неуспешный": failed_probes / count,
        "удаление": remove_probes / count,
        "кластер": float(table.statistics()["максимальный кластер"]),
        "удалено": float(table.tombstones),
    }


def show_open_addressing(sample: list[Equipment]) -> None:
    """Шаг 5. Открытая адресация и стратегии пробирования."""
    title("5. ОТКРЫТАЯ АДРЕСАЦИЯ: ЛИНЕЙНОЕ, КВАДРАТИЧНОЕ, ДВОЙНОЕ ХЕШИРОВАНИЕ")
    table_size = 37
    print(f"    Во всех трёх случаях таблица имеет {table_size} позиций, загружено {len(sample)}")
    print(f"    записей (коэффициент заполнения {len(sample) / table_size:.2f}), хеш-функция 'mix'.")
    print("    В таблице измерено среднее число проверяемых позиций (проб) на одну операцию.")
    print()

    rows: list[list[str]] = []
    for strategy in ("linear", "quadratic", "double"):
        stats = measure_strategy(sample, strategy, table_size)
        rows.append(
            [
                strategy,
                f"{stats['вставка']:.2f}",
                f"{stats['поиск успешный']:.2f}",
                f"{stats['поиск неуспешный']:.2f}",
                f"{stats['удаление']:.2f}",
                f"{int(stats['кластер'])}",
            ]
        )
    print_table(
        ["стратегия", "вставка", "поиск успешный", "поиск неуспешный", "удаление", "макс. кластер"],
        rows,
    )
    print()
    print("    Вид таблицы после вставки (первые 20 позиций):")
    print("    Обозначения: «.» - свободная позиция, число - инвентарный номер.")
    for strategy in ("linear", "quadratic", "double"):
        table = OpenAddressingHashTable(
            table_size=table_size, probe=strategy, hash_func="mix", max_load_factor=1.0
        )
        for item in sample:
            table.insert(item)
        print(f"      {strategy:>9}: " + " ".join(f"{cell:>5}" for cell in table.slots_view()[:20]))
    print()
    print("    Линейное пробирование собирает длинные кластеры, квадратичное разбивает их")
    print("    на короткие цепочки, двойное хеширование распределяет записи наиболее")
    print("    равномерно и даёт минимальное число проб на неуспешный поиск.")


# ---------------------------------------------------------------------------
# 6. Tombstone
# ---------------------------------------------------------------------------

def show_tombstone(sample: list[Equipment]) -> None:
    """Шаг 6. Удаление через метку удаления."""
    title("6. УДАЛЕНИЕ ЧЕРЕЗ TOMBSTONE (МЕТКУ УДАЛЕНИЯ)")
    table = OpenAddressingHashTable(table_size=37, probe="linear", hash_func="mix", max_load_factor=1.0)
    for item in sample:
        table.insert(item)

    print("    Обозначения в таблице: «.» - свободная позиция, «x» - метка удаления,")
    print("    число - инвентарный номер записи.")
    print("    Порядок элементов в таблице до удаления (видны кластеры):")
    print("      " + " ".join(f"{cell:>5}" for cell in table.slots_view()[:24]))
    removed_key = 29
    print()
    print(f"    Удаляем INV-{removed_key:04d} (запись стоит внутри кластера из трёх записей):")
    print(f"      удаление выполнено: {table.remove(removed_key)}")
    print(f"      поиск INV-{removed_key:04d} после удаления: "
          f"{'не найдено' if table.search(removed_key) is None else 'найдено'}")
    print("      " + " ".join(f"{cell:>5}" for cell in table.slots_view()[:24]))
    stats = table.statistics()
    print(f"      записей: {stats['записей']}, меток удаления: {stats['меток удаления']}, "
          f"максимальный кластер: {stats['максимальный кластер']}")
    print()
    print("    Ключи, стоящие дальше по цепочке пробирования, всё ещё находятся:")
    found_after = [item.id for item in sample if item.id != removed_key and table.search(item.id) is not None]
    print(f"      найдено {len(found_after)} из {len(sample) - 1} ожидаемых записей")
    print()
    print("    Пока метки удаления занимают позиции, число проб растёт. «Подчистка»")
    print("    таблицы (рехеширование) убирает метки и восстанавливает плотность:")
    start = table.probes
    for item in sample:
        table.search(item.id)
    probes_before = table.probes - start
    table.resize(table.table_size)
    start = table.probes
    for item in sample:
        table.search(item.id)
    probes_after = table.probes - start
    stats = table.statistics()
    print(f"      поиск всех записей до resize: {probes_before} проб "
          f"({probes_before / len(sample):.2f} на запись)")
    print(f"      поиск всех записей после resize: {probes_after} проб "
          f"({probes_after / len(sample):.2f} на запись)")
    print(f"      меток удаления после resize: {stats['меток удаления']}, "
          f"максимальный кластер: {stats['максимальный кластер']}")


# ---------------------------------------------------------------------------
# 7. Рехеширование
# ---------------------------------------------------------------------------

def show_resize(sample: list[Equipment]) -> None:
    """Шаг 7. Автоматическое увеличение таблиц."""
    title("7. РЕХЕШИРОВАНИЕ (RESIZE): АВТОМАТИЧЕСКОЕ УВЕЛИЧЕНИЕ ТАБЛИЦ")
    chain = ChainingHashTable(table_size=4, hash_func="mix", max_load_factor=1.0)
    print("    Метод цепочек, порог заполнения 1.0, начальный размер 4 бакета:")
    for item in sample:
        before = chain.table_size
        chain.insert(item)
        if chain.table_size != before:
            print(f"      после вставки INV-{item.id:04d} таблица увеличена: "
                  f"{before} -> {chain.table_size} бакетов")
    print(f"      итог: бакетов {chain.table_size}, записей {chain.size}, "
          f"коэффициент заполнения {chain.load_factor:.2f}")
    print(f"      все записи на месте: "
          f"{sorted(item.id for item in chain.items()) == sorted(item.id for item in sample)}")
    print()

    open_table = OpenAddressingHashTable(table_size=8, probe="linear", hash_func="mix", max_load_factor=0.75)
    print("    Открытая адресация, порог заполнения 0.75, начальный размер 8 позиций:")
    for item in sample:
        before = open_table.table_size
        open_table.insert(item)
        if open_table.table_size != before:
            print(f"      после вставки INV-{item.id:04d} таблица увеличена: "
                  f"{before} -> {open_table.table_size} позиций")
    print(f"      итог: позиций {open_table.table_size}, записей {open_table.size}, "
          f"коэффициент заполнения {open_table.load_factor:.2f}")
    print(f"      все записи на месте: "
          f"{sorted(item.id for item in open_table.items()) == sorted(item.id for item in sample)}")


# ---------------------------------------------------------------------------
# 8. Влияние коэффициента заполнения
# ---------------------------------------------------------------------------

def show_load_factor_effect() -> None:
    """Шаг 8. Влияние коэффициента заполнения на число проб."""
    title("8. ВЛИЯНИЕ КОЭФФИЦИЕНТА ЗАПОЛНЕНИЯ НА ЧИСЛО ПРОБ (ЛИНЕЙНОЕ ПРОБИРОВАНИЕ)")
    random.seed(2026)
    table_size = 101
    repetitions = 5
    print(f"    Таблица из {table_size} позиций, линейное пробирование, хеш-функция 'mix'.")
    print(f"    Для каждого коэффициента заполнения выполнено {repetitions} измерений на разных")
    print("    наборах ключей; число проб считается при поиске 2000 отсутствующих ключей.")
    print()
    rows: list[list[str]] = []
    for alpha in (0.1, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95):
        count = int(table_size * alpha)
        measured_values: list[float] = []
        for _ in range(repetitions):
            keys = random.sample(range(100_000, 200_000), count)
            table = OpenAddressingHashTable(
                table_size=table_size, probe="linear", hash_func="mix", max_load_factor=1.0
            )
            for key in keys:
                table.insert(Equipment(key, "Техника", "Аудитория 1"))
            start = table.probes
            for absent in range(300_000, 302_000):
                table.search(absent)
            measured_values.append((table.probes - start) / 2000)
        measured = sum(measured_values) / len(measured_values)
        theory = 0.5 * (1.0 + 1.0 / (1.0 - alpha) ** 2)
        rows.append([f"{alpha:.2f}", f"{count}", f"{measured:.2f}", f"{theory:.2f}"])
    print_table(["коэф. заполнения", "записей", "проб (измерено)", "проб (теория)"], rows)
    print()
    print("    Теоретическая формула для неуспешного поиска: 0.5 * (1 + 1/(1-a)^2).")
    print("    При приближении к единице число проб растёт лавинообразно, поэтому таблицу")
    print("    увеличивают заранее, не доводя коэффициент заполнения до 1.")


# ---------------------------------------------------------------------------
# 9. Сводка по сложностям
# ---------------------------------------------------------------------------

def show_summary() -> None:
    """Шаг 9. Сводка по сложностям."""
    title("9. СВОДКА ПО СЛОЖНОСТЯМ")
    rows = [
        ["операция", "метод цепочек", "открытая адресация"],
        ["вставка", "O(1) в среднем", "O(1) в среднем"],
        ["поиск", "O(1 + a) в среднем", "O(1/(1-a)) в среднем"],
        ["удаление", "O(1 + a) в среднем", "O(1/(1-a)) в среднем"],
        ["худший случай", "O(n)", "O(n)"],
        ["память", "O(m + n)", "O(m)"],
    ]
    print_table(rows[0], rows[1:])
    print()
    print("    a - коэффициент заполнения (n / m).")
    print("    При a <= 0.75 обе стратегии дают практически константное время операций.")
    print("    Метод цепочек не требует меток удаления и допускает a > 1, но тратит")
    print("    дополнительную память на узлы цепочек.")
    print("    Открытая адресация экономна по памяти, но требует tombstone и")
    print("    рехеширования при росте коэффициента заполнения.")


def main() -> None:
    """Точка входа: последовательный прогон всех демонстрационных шагов."""
    sample = make_sample_equipment()
    show_domain(sample)
    show_hash_functions(sample)
    show_collisions(sample)
    show_chaining(sample)
    show_open_addressing(sample)
    show_tombstone(sample)
    show_resize(sample)
    show_load_factor_effect()
    show_summary()
    print()
    print("=" * 78)
    print("ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
    print("=" * 78)


if __name__ == "__main__":
    main()
