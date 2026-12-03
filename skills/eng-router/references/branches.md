# Ветки ENG: фокусы ↔ события ↔ идеи ↔ локализация

Подсказка, чтобы не искать связи вслепую. **Авторитетный источник — `eng branch <ветка>`**: он считает связи вживую по реальным ссылкам из фокусов. Здесь только имена, без номеров строк (файлы перезаливают, строки плывут). Таблица собрана по срезу ветки `greatbritain`.

Секции фокусов помечены в файле комментариями `### … ###`; `eng ls focus` выводит их с размерами. Вход ветки — первый фокус секции (на шесть из них указывают shortcut: `labour`→Blair, `tories`, `libdem`, `military`, `economy`, `foreign`).

| Ветка (секция фокусов) | Вход | События (namespace) | Идеи в `Britain_ideas.txt` (группа:секция) | Секции ENG-loc |
|---|---|---|---|---|
| Tony Blair Tree | `ENG_blair_prem` | `britain_blair` | `country:Blair`, `hidden_ideas:Blair` | `Blair` → `ideas` → `Events` |
| Brown Tree | `ENG_brown_speach` | `britain_brown` | `country:Blair`, `hidden_ideas:Brown` | `Brown` → `Ideas` → `Tooltips` → `Events` |
| Miliband | `ENG_red_ed` | `britain_miliband` | `country:Blair`, `hidden_ideas:MILIBAND` | `Miliband` → `Ideas` → `Events` |
| Corbyn | `ENG_hurricane_of_change` | `britain_corbyn` | `country:CORBYN` (+ `country:Blair`), `hidden_ideas:Corbyn` | `Corbyn` → `Ideas` → `Events` → `Decisions` |
| Starmer | `ENG_starmageddon` | `britain_starmer` | `country:Starmer` (+ `country:Blair`) | `Starmer` → `Ideas` → `Events` |
| Commi | `ENG_britain_road_socialism` | — | — | `Commi Tree` |
| Libdem | `ENG_freedom_justice_honesty` | `britain_libdems` | `country:LIBDEMS`, `hidden_ideas:LIB DEMS` | `Libdem Tree` → `Events` → `Ideas` |
| Conservative Party | `ENG_triumph_conservative_party` | `britain_tories` | `country:Cameron` (+ `country:FOREIGN POLICY`), `hidden_ideas:Cameron`, `hidden_ideas:Howard` | `Conservative Party Tree` → `Ideas` → `Events` |
| Boriska | `ENG_back_boris` | `britain_boris` | `country:BORIS JOHNSON`, `hidden_ideas:BORIS JOHNSON` | `Boriska Tree` → `Decision` → `ideas` → `Events` |
| Theresa May | `ENG_strong_stable` | `britain_may` | `country:THERESA MAY`, `hidden_ideas:THERESA MAY` | `Theresa May Tree` → `Ideas` → `Events` |
| Lizz Truss | `ENG_growth_growth_growth` | `britain_truss`, `britain_sunak` (+ `britain_boris`) | `country:BREXIT`, `hidden_ideas:THERESA MAY` | `Liz Truss Tree` → `Events` → `Ideas` |
| Farage | `ENG_take_back_control` | `britain_farage` (+ `britain_foreign`) | `country:FARAGE`, `hidden_ideas:FARAGE` | `Farage Tree` → `Ideas` → `Events` |
| Nick Griffin | `ENG_standing_up_great_britain` | — | — | `Nick Griffin Tree` |
| Monarchy | `ENG_neo_royalism` | — | (идеи королевы в `country:BASE`) | `Monarchy Tree` |
| Brexit | `ENG_destination_brexit` | `britain_brexit` | `country:BREXIT`, `AA_laws_structures` | `Brexit Tree` → `Tooltips` → `Events` → `ideas` |
| Military | `ENG_lessons_kosovo` | `britain_military` | `hidden_ideas:Military`, `country:ARMY` | `Military Tree` → `Events`, затем `Army Ideas`/`Army Tooltips` |
| Economy | `ENG_calm_before_storm` | `britain_economy` | `hidden_ideas:ECONOMY`, `AA_Companies` | `Economy Tree` → `Tooltips` → `Decisions` → `Events`, затем `Economy Ideas`/`Economy Tooltips` |
| Foreign policy | `ENG_rule_britannia` | `britain_foreign` (самый большой namespace) | `country:FOREIGN POLICY` | `Foreign Policy Tree` → `Tooltips` → `Ideas` → `decisions` → `Events` |
| Green | `ENG_green_england_wales` | — | — | **своей секции нет: ключи Green лежат в хвосте `Monarchy Tree`** |

## Неочевидное (то, что дорого открывать заново)

- **Идеи эпохи Labour лежат в одной секции.** Блок `country:Blair` обслуживает Blair, Brown, Miliband и частично Corbyn/Starmer. Искать идею Brown в секции `Brown` бесполезно: смотреть `eng ctx <ID>` или `eng ls ideas Blair`.
- **Идеи Truss берутся из чужих секций**: `country:BREXIT` и `hidden_ideas:THERESA MAY`.
- **Ветки без событий и идей** (Commi, Nick Griffin, Monarchy, Green): только фокусы и их `completion_reward`.
- **Общие системы живут вне веток**: `country:BASE`, `country:Parliament`, `country:ARMY`, `hidden_ideas:ECONOMY`, `hidden_ideas:Military`, а также `Unionism Mehanic`, `Parlament`, `Unionism Events`, `Parlament Events`, `Migration` в начале и конце ENG-loc: см. `../../eng-systems/SKILL.md`.
- **Подсекции loc не всегда честны.** Ключи события могут лежать под соседним заголовком (например, часть ключей событий Farage идёт внутри блока `Ideas`). Ищи по ключу: `eng loc '<ID>*'`, а не по заголовку секции.
- **Namespace может быть разбросан.** У `britain_blair` два события лежат далеко от остальных: диапазон `eng ls events` показывает кластеры, а не один отрезок.
- **Событие часто вызывают не из ветки.** `eng branch` показывает только то, что вызывают фокусы ветки; остальные события namespace вызывают другие события, решения, on_actions или годовые эффекты (`eng hooks`).
