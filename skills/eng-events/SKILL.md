---
name: eng-events
description: 'Navigate, edit and review British events (events/Britain.txt, ~210 events, 18 namespaces britain_*, ~55k tokens) and their localisation: find an event or chain, who fires it, its options and loc keys without reading the file. Use together with eng-router for any ENG event work.'
---

# ENG: события

Файл `events/Britain.txt` ≈ 55k токенов (6,5k строк): **целиком не читать**. `eng` = `python3 -I skills/eng-router/scripts/eng_nav.py`.

## Как добраться

| Нужно | Команда |
|---|---|
| Все namespace: число событий, кластеры строк, цепочки | `eng ls events` |
| События namespace или цепочки (по части названия) | `eng ls events britain_brexit`, `eng ls events referendum` |
| Событие: заголовок, опции, картинка, кто вызывает, что вызывает | `eng ctx britain_brown.8` |
| Блок события + title/desc/опции из loc | `eng show britain_brown.8` |
| ID неизвестен | `eng find <слова> -k event` |
| Все вхождения ID (в том числе в общих файлах) | `eng refs <ID>` |
| Что в ветке вызывает события и сколько их в namespace осталось «внешних» | `eng branch <ветка>` |
| Недостижимые события, события без loc, спрайты картинок | `eng lint --only events,assets` |

## Устройство (срез greatbritain)

- 214 событий: 201 `country_event`, 13 `news_event`. 18 namespace: объявления `add_namespace` в начале файла, число объявленных и используемых совпадает.
- У каждого события `id`, `title`, `desc`, `is_triggered_only = yes`. `picture` у 186, `major` у 12, `immediate` у 2, `hidden` у 1. Опции `option = { name = … }`.
- ID формата `namespace.N`. Дыры в нумерации сейчас: `britain_blair.9`, `britain_foreign.50`, `britain_foreign.75`: не занимать номера, не проверив `eng refs`.
- Цепочки размечены комментарием в нулевой колонке (`#Third Way`), по ним `ls events` группирует события. Комментарий относится ко всем событиям до следующего.
- Namespace по размеру: `britain_foreign` 82, `britain_economy` 23, `britain_brown` 16, `britain_farage` 15, `britain_boris` 13, `britain_blair` 12, остальные меньше 10. Какие ветки к каким namespace относятся: `../eng-router/references/branches.md`.

## Локализация события

Ключи в ENG-loc: `ID.t` (заголовок), `ID.d` (текст), `ID.a`, `ID.b`… (опции). Они лежат в подсекции `Events` своей ветки, а события юнионизма и парламента в `Unionism Events` и `Parlament Events`. Самая большая подсекция `Events` (в конце) принадлежит `Foreign policy`. Заголовки секций не всегда честны: искать `eng loc 'ID*'`.

## Кто вызывает событие

Фокусы (`country_event = { id = … days = … }`), другие события и их опции, решения, `on_actions` (`99_ENG_on_actions.txt`), эффекты. Часть вызывает общий `common/scripted_effects/00_yearly_effects.txt` (`britain_blair.12/.13`, `britain_economy.*`). `eng ctx` → `used-by` и `used-by вне определений ENG`; `eng hooks` показывает такие файлы целиком. Так как все события `is_triggered_only`, событие без вызывающего никогда не сработает.

## Чек-лист нового или правленого события

- Namespace объявлен; `id` уникален и без дыр; в нулевой колонке комментарий цепочки.
- Есть `.t`, `.d` и ключ каждой опции в ENG-loc (`eng ctx` → `title`, `opt …: — нет в локализации —`).
- Вызывающий существует (`ctx` → `used-by`), `days`/`random_days` заданы осознанно.
- Картинка: `picture = GFX_…` должна быть в `MD_eventpictures_alt.gfx` или другом `.gfx` (`eng refs <GFX_имя>`).
- Правила содержания: `../tdf-country-content/references/event-loc.md`. Правка CRLF-файла: `../eng-router/references/workflows.md`, п. 2.

## Формат

`Britain.txt`: BOM, CRLF, отступы смешаны (пробелы в большинстве блоков, табы в части). Повторять отступы соседнего блока, файл не нормализовать.
