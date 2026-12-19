"""Модель записи реестра учебного оборудования.

Данные записи:
    id     - уникальный инвентарный номер (ключ хеш-таблицы);
    name   - наименование единицы оборудования;
    room   - аудитория, в которой хранится единица;
    status - состояние единицы («Свободно», «Обслуживание», «Выдано»).
"""

from __future__ import annotations

from dataclasses import dataclass

STATUS_OK: str = "Свободно"
STATUS_REPAIR: str = "Обслуживание"
STATUS_ISSUED: str = "Выдано"

#: Допустимые состояния единицы оборудования.
STATUSES: tuple[str, str, str] = (STATUS_OK, STATUS_REPAIR, STATUS_ISSUED)


@dataclass(slots=True)
class Equipment:
    """Единица учебного оборудования.

    Атрибуты:
        id: уникальный инвентарный номер, ключ хеш-таблицы.
        name: наименование оборудования.
        room: аудитория размещения.
        status: состояние единицы (см. STATUSES).
    """

    id: int
    name: str
    room: str
    status: str = STATUS_OK

    def __str__(self) -> str:
        return f"INV-{self.id:04d} «{self.name}» - {self.room} ({self.status})"


def make_sample_equipment() -> list[Equipment]:
    """Исходные записи реестра из технического задания (9 штук).

    Записи добавляются строго в указанном в задании порядке.
    Инвентарные номера идут не по порядку, поэтому при начальном размере
    таблицы m = 13 возникают коллизии хеш-адресов.
    """
    return [
        Equipment(26, "Проектор", "A-201", STATUS_OK),
        Equipment(39, "3D-принтер", "A-305", STATUS_REPAIR),
        Equipment(52, "Осциллограф", "B-214", STATUS_OK),
        Equipment(14, "Ноутбук", "A-108", STATUS_ISSUED),
        Equipment(27, "Маршрутизатор", "B-214", STATUS_OK),
        Equipment(40, "Набор микроконтроллеров", "A-305", STATUS_ISSUED),
        Equipment(16, "Веб-камера", "A-108", STATUS_OK),
        Equipment(29, "Графический планшет", "A-201", STATUS_REPAIR),
        Equipment(42, "Лазерный принтер", "A-108", STATUS_OK),
    ]
