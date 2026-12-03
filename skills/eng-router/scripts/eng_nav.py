#!/usr/bin/env python3
"""eng_nav — навигатор по британскому (ENG) контенту TDF/MDC.

Находит нужный фрагмент одним коротким вызовом, не заставляя читать файлы на десятки
тысяч токенов. Индекс строится на лету из актуальных файлов (≈1 с); кэша и сохранённых
номеров строк нет, поэтому после перезаливки файлов в ветку вывод остаётся точным.

    map                  карта британских файлов (строки, ≈токены, роль) и ENG-фрагменты в общих файлах
    ls ALIAS [СЕКЦИЯ]    секции и определения файла; для focus — контур ветки с prerequisite
    find СЛОВА…          поиск по ID, названиям и описаниям (английская локализация)
    branch ВЕТКА         досье ветки фокусов: события, идеи, решения, эффекты, строки локализации
    show ID              точный блок определения + локализация
    ctx ID               досье: где лежит, текст, связи (исходящие и входящие), флаги
    lint [--only ГРУППЫ] проверки: фокусы, события, ссылки, scripted loc, спрайты, теги, дубли loc
    hooks                файлы вне ENG, которые ссылаются на ENG-определения (смотреть перед переименованием)
    refs ТОКЕН           все вхождения токена в мод, сгруппированные по файлам
    loc КЛЮЧ             записи локализации (КЛЮЧ* — по префиксу)

Примеры (из корня репозитория):
    python3 -I skills/eng-router/scripts/eng_nav.py map
    python3 -I skills/eng-router/scripts/eng_nav.py find barnett
    python3 -I skills/eng-router/scripts/eng_nav.py ctx ENG_third_way

Инструмент только читает файлы: ничего не меняет и не требует сети. Это статический
анализ текста, а не проверка в игре.

Коды выхода: 0 — найдено; 1 — ничего не найдено; 2 — ошибка входных данных.
Реализация: пакет eng_nav_lib рядом со скриптом (core: индекс, commands: команды, lint: проверки, cli: разбор аргументов).
"""
import sys
from pathlib import Path

# `python -I` не добавляет каталог скрипта в sys.path: подключаем пакет рядом со скриптом явно.
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from eng_nav_lib import cli, commands, core, lint  # noqa: E402
from eng_nav_lib.cli import main  # noqa: E402

# Обратная совместимость: тесты обращаются к именам как к атрибутам этого модуля.
for _module in (core, commands, lint, cli):
    globals().update({name: value for name, value in vars(_module).items() if not name.startswith("__")})

if __name__ == "__main__":
    sys.exit(main())
