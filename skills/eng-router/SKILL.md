---
name: eng-router
description: 'Entry router for British content (tag ENG, plus SCO/WAS/NIR) in TDF/MDC, branch greatbritain. Use BEFORE any work with British focuses, events, ideas, decisions, localisation, parliament, unionism, ENG IDs or ENG bugs. Gives a file map and the eng_nav.py CLI that finds the needed fragment in 1-3 short calls instead of reading files of hundreds of thousands of tokens.'
---

# eng-router: британский контент без чтения файлов целиком

Ядро ENG ≈ 450k токенов: дерево фокусов ≈ 190k, локализация ≈ 97k, события ≈ 55k, идеи ≈ 40k. **Не читать эти файлы целиком и не греппить вслепую.** `eng_nav.py` строит индекс на лету (≈ 0,5–1 с) из актуальных файлов. Номера строк нигде не хранятся: ветку часто перезаливают, и сохранённые номера быстро врут. Вывод CLI всегда точен.

Запуск из корня репозитория (дальше `eng`):

    python3 -I skills/eng-router/scripts/eng_nav.py <команда>

## Задача → команда

| Задача | Команда | ≈ токенов |
|---|---|---|
| Знаю слово из названия («Barnett», «Brexit», «Lords»), ID не знаю | `eng find barnett` (`-k focus/event/idea/decision`) | 100–400 |
| Что принадлежит ветке: события, идеи, решения, строки loc | `eng branch farage` | 500–800 |
| Список веток / контур ветки (ID, строки, (x,y), prerequisite) | `eng ls focus` / `eng ls focus farage` | 400 / 25 на фокус |
| Всё про один ID: место, текст, связи, флаги, кто вызывает | `eng ctx ENG_third_way` | 200–400 |
| Точный блок определения + title/desc из loc | `eng show ENG_third_way` (`--all`, `-n`) | размер блока |
| Кто ссылается на токен (эффект, флаг, спрайт, ключ) | `eng refs ENG_british_unionism_change` | 100–300 |
| Какие **чужие** файлы ссылаются на ENG (смотреть перед переименованием) | `eng hooks` (`--names`) | ≈ 300 |
| Списки: `ls events [ns]`, `ls ideas [секция]`, `ls decisions`, `ls effects`, `ls sgui`, `ls loc [ветка]` | | 100–600 |
| Текст локализации | `eng loc 'ENG_blair_*'` | |
| Все файлы, размеры, ENG-кластеры в общих файлах | `eng map` | ≈ 1,2k |
| Проверить британский контент: структура фокусов, недостижимые события, висячие ссылки, scripted loc, спрайты, пути тегов, дубли loc | `eng lint` (`--only focus,events,refs,sloc,assets,tags,loc`) | ≈ 1,7k |

Порядок: `find`/`branch`/`ls` → `ctx`/`show`. `sed -n 'A,Bp'` по номерам из вывода — только если нужен контекст вокруг блока. Коды выхода: 0 найдено, 1 не найдено, 2 ошибка ввода.

## Карта файлов (пути от `mdredux/`)

| Тема | Файл | Масштаб |
|---|---|---|
| Фокусы | `common/national_focus/United Kingdom_Focus_Tree.txt` | ≈ 30k строк, ~860 фокусов, 19 веток, 6 shortcut |
| События | `events/Britain.txt` | ≈ 6,5k строк, ~210 событий, 18 namespace `britain_*` |
| Идеи | `common/ideas/Britain_ideas.txt` + ENG-кластеры в `AA_Companies`, `AA_Branches`, `AA_laws_structures`, `AA_laws_economic_special` | ≈ 5k строк, ~350 (+~85 в AA_*) |
| Решения | `common/decisions/United Kingdom.txt`, `decisions/categories/united_kingdom_decision_categories.txt` | ≈ 2k строк, ~64 решения, 4 категории |
| Локализация | `localisation/english/MD_focus_ENG_l_english.yml`: **всё** ENG (фокусы, события, идеи, решения, подсказки); плюс ENG-ключи в общих `*_l_english.yml` (`eng map`) | ≈ 2,4k строк, ≈ 2,3k ключей |
| Механики | `common/scripted_effects/99_ENG_scripted_effects..txt`, `ENG_political_leaders.txt`; `common/scripted_guis/ENG_scripted_gui.txt`; `common/scripted_localisation/{ENG,99_ENG}_scripted_localisation.txt`; `common/on_actions/99_ENG_on_actions.txt` | см. `eng-systems` |
| Мелкие определения | `dynamic_modifiers/09_britain_…`, `modifier_definitions/ENG_…`, `country_leader/ENG_traits.txt`, `opinion_modifiers/United_Kingdom.txt`, `military_industrial_organization/organizations/MD_ENG_organizations.txt`, `autonomous_states/MDC_britain_autonomies.txt`, `factions/templates/99_ENG.txt` (всё под `common/`) | десятки строк |
| История, теги | `common/history/countries/{ENG - United Kingdom, SCO - Scotland, WAS - Wales, NIR - Northern Ireland}.txt`; `common/country_tags/` | история ENG ≈ 2,5k строк одним блоком `2000.1.1` |
| Интерфейс | `interface/british_parlament.gfx`, `eng_scripted_gui.gui`, `MDC_ENG_parlament.gui`; спрайты идей и событий лежат в общих `MD_ideas_alt.gfx`, `MD_eventpictures_alt.gfx`, `MD_decisions_alt.gfx` | |

## Узкие скиллы (открывать по задаче)

| Работа с… | Скилл |
|---|---|
| деревом фокусов | `../eng-focus-tree/SKILL.md` |
| событиями | `../eng-events/SKILL.md` |
| идеями, решениями, модификаторами, MIO | `../eng-ideas-decisions/SKILL.md` |
| юнионизмом, парламентом, лидерами, деволюцией, экономикой | `../eng-systems/SKILL.md` |
| связью ветка ↔ события ↔ идеи ↔ loc | `references/branches.md` |
| правкой CRLF-файлов, переименованием ID, поиском багов | `references/workflows.md` |

Правила написания контента (focus-design, event-loc, decision-design, national-spirits) остаются в `../tdf-country-content/SKILL.md`; этот скилл отвечает на вопрос «где лежит и как достать».

## Грабли

- **Окончания строк.** Все британские файлы целиком в CRLF; BOM у `Britain.txt`, `MD_focus_ENG_l_english.yml`, `SCO`/`WAS` history, у дерева фокусов и `Britain_ideas.txt` BOM нет. Отступы смешаны: пробелы в `99_ENG_on_actions.txt`, `99_ENG_scripted_effects..txt` и в большей части `Britain.txt`, табы в остальном. Многострочный `str_replace` на CRLF не совпадёт: рецепты в `references/workflows.md`. Правила формата: `../tdf-country-content/references/file-formatting.md` (точечные правки, соседний блок образец).
- **Опечатки в именах — это API.** `britih_unionism_gui`, `99_ENG_scripted_effects..txt` (две точки), `Parlament`, `Mehanic`, `Lizz Truss`, `Bugurt`, `Speach`: не «чинить» без замены всех ссылок (`eng refs`, `eng hooks`).
- **Все события `is_triggered_only`.** Событие без вызывающего мертво: проверять `eng ctx` (`used-by`) и `eng hooks` (часть событий вызывают годовые эффекты вне ENG).
- **Иконки фокусов** (~660 уникальных) в этом checkout не определены, это внешняя зависимость, а не ошибка. Спрайты идей и событий проверяются: `eng ctx` показывает `picture → GFX`.
- **`set_leader_ENG`** и флаги `set_<идеология>`: явного вызывающего кода в checkout нет (внешний механизм MD). Не считать мёртвым кодом.
- **Файл ≠ игра.** Всё это статический анализ текста; поведение в игре проверяется только запуском.

## Поддержка инструмента

Тесты: `python3 -I -m unittest discover -s skills/eng-router/tests`. Линт кода: `ruff check skills/eng-router`. Инструмент только читает файлы. Устройство: `scripts/eng_nav.py` (тонкий вход) + пакет `scripts/eng_nav_lib/`: `core` (сканер, реестр, loc), `commands`, `lint`, `cli`. Новый тип определений добавляется в `SPECS` и `extract_defs` (`core.py`), новая проверка в `lint.py` (+ тест с дефектом в фикстуре). Коды `lint`: 0 находок нет, 1 есть находки, 2 ошибка ввода; находка = «подозрительно по тексту», а не «сломано в игре».
