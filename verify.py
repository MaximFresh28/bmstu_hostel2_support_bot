import sys
from pathlib import Path
from journal import LOG_PATH, check_journal

path = LOG_PATH

if len(sys.argv) > 1:
    path = Path(sys.argv[1])

if not path.is_file():
    sys.exit("Файл журнала не найден")

number, last_hash = check_journal(path)

if last_hash is None:
    sys.exit(f"Ошибка в строке {number}")

if number == 0:
    sys.exit("Журнал пуст")

print("Цепочка SHA-256 корректна")
print("Проверено записей:", number)
print("Последний хэш:", last_hash)