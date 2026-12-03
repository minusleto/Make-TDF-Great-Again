---
name: eng-focus-tree
description: 'Navigate, edit and review the British focus tree (United Kingdom_Focus_Tree.txt, 19 branches, ~860 focuses, ~190k tokens): find a focus or branch, its prerequisites, coordinates, linked events, ideas and localisation without reading the file. Use together with eng-router for any ENG focus work.'
---

# ENG: дерево фокусов

Файл `common/national_focus/United Kingdom_Focus_Tree.txt` весит ≈ 190k токенов: **целиком не читать никогда**. Дерево `united_kingdom_focus` привязано к `original_tag = ENG`, у него 6 shortcut (labour, tories, libdem, military, economy, foreign). `eng` = `python3 -I skills/eng-router/scripts/eng_nav.py`.

## Как добраться

| Нужно | Команда |
|---|---|
| Список веток с размерами и входными фокусами | `eng ls focus` |
| Контур ветки: ID, строки, абсолютные `(x,y)`, `<-prerequisite`, `x:`исключающие, название | `eng ls focus <часть названия ветки>` |
| Что ветка вызывает: события, идеи, решения, эффекты, строки loc | `eng branch <ветка>` |
| Один фокус: позиция, prereq/дети, события, идеи, флаги, кто ссылается | `eng ctx <ID>` |
| Блок фокуса + title/desc | `eng show <ID>` |
| ID неизвестен | `eng find <слова> -k focus` |
| Кто проверяет/использует фокус (`has_completed_focus` и т. п.) | `eng refs <ID>` |
| Проверка дерева: координаты, циклы, исключающие, висячие ссылки, названия | `eng lint --only focus,refs` |

В `ls focus` формат `A|B & C` значит: prerequisite-блок с A или B **и** блок с C. Внутри одного блока фокусы связаны через OR, несколько блоков через AND.

## Скелет фокуса (срез greatbritain, 861 фокус)

У каждого: `id`, `icon`, `x`, `y`, `cost`, `search_filters`, `available`, `completion_reward`, `ai_will_do`. Необязательные: `relative_position_id` (у 842), `bypass` (63), `mutually_exclusive` (52). `prerequisite` почти всегда однострочный (11 из 1049 блоков многострочные). Перед фокусом стоит комментарий `#English Name` (соглашение проекта). Ключ локализации равен ID, описание `ID_desc`.

Позиции задаются цепочками `relative_position_id`: координаты в `x`,`y` относительные. Абсолютные считает `ls focus`/`ctx`; `(?)` значит цикл или фокус-якорь не найден.

## Ветки

Партии по эпохам: Tony Blair Tree, Brown Tree, Miliband, Corbyn, Starmer, Commi, Libdem, Conservative Party, Boriska, Theresa May, Lizz Truss, Farage, Nick Griffin, Green. Сквозные: Monarchy, Brexit, Military, Economy, Foreign policy. Для каждой, где лежат её события, идеи и loc: `../eng-router/references/branches.md`.

## Чек-лист нового или правленого фокуса

- ID уникален (`eng find`); есть `ID` и `ID_desc` в ENG-loc, в секции своей ветки (`eng branch` → `loc`).
- `prerequisite`, `bypass`, `mutually_exclusive` ссылаются на существующие фокусы; исключающие проставлены с обеих сторон.
- `(x,y)` не совпадают с чужими; цепочка `relative_position_id` без циклов.
- Вызываемые события существуют и `is_triggered_only` (`ctx` → `fires/uses events`); идеи из `add_ideas` существуют (многие лежат в чужих секциях: `ctx` → `ideas`).
- Иконка: спрайты фокусов определены вне этого checkout, локально они не проверяются.
- Правила содержания (prerequisite, available, bypass, награды, AI): `../tdf-country-content/references/focus-design.md`, `focus-loc.md`.
- Правка CRLF-файла: `../eng-router/references/workflows.md`, п. 2.

## Грабли

- Ключи loc Green лежат в хвосте секции `Monarchy Tree` (своей секции нет).
- Фокус и идея могут делить имя (14 пар, например `ENG_act_2001`): `eng ctx` покажет оба, `-k focus` выберет фокус.
- Фокусы, которых нет в ENG-loc, `ctx` помечает `title: — нет в локализации…`; сначала проверить общую локализацию, затем считать находкой.
