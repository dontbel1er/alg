#!/usr/bin/env bash
# Запуск всех демонстраций и тестов по заданиям.
# Использование: bash run_all.sh   (или Git Bash / WSL)
set -u
cd "$(dirname "$0")"

export PYTHONIOENCODING=utf-8
status=0

for dir in 0*/; do
    [ -d "$dir" ] || continue
    name="${dir%/}"
    echo ""
    echo "############################################################"
    echo "# $name"
    echo "############################################################"

    if [ -f "$dir/main.py" ]; then
        echo "--- демонстрация: python main.py ---"
        (cd "$dir" && python main.py) || status=1
    fi

    if ls "$dir"/test_*.py >/dev/null 2>&1; then
        echo "--- тесты: python -m unittest discover ---"
        (cd "$dir" && python -m unittest discover -p "test_*.py" -v) || status=1
    fi
done

echo ""
if [ "$status" -eq 0 ]; then
    echo "ВСЕ ЗАДАНИЯ ВЫПОЛНЕНЫ УСПЕШНО"
else
    echo "ЕСТЬ ОШИБКИ - см. вывод выше"
fi
exit $status
