---
name: eng-ideas-decisions
description: 'Navigate British national spirits/ideas (Britain_ideas.txt plus ENG clusters in AA_* files), decisions and categories, dynamic modifiers, modifier definitions, leader traits, opinion modifiers and MIO organisations without reading whole files. Use together with eng-router for any ENG idea or decision work.'
---

# ENG: идеи, решения, модификаторы

`eng` = `python3 -I skills/eng-router/scripts/eng_nav.py`. Идеи ≈ 40k токенов, решения ≈ 14k: **целиком не читать**.

## Как добраться

| Нужно | Команда |
|---|---|
| Секции идей с числом и кластерами строк | `eng ls ideas` |
| Идеи секции (часть названия или имени) | `eng ls ideas Blair`, `eng ls ideas AA_Companies`, `eng ls ideas queen` |
| Идея: картинка → спрайт, модификаторы, кто добавляет/снимает | `eng ctx ENG_act_2001 -k idea` |
| Решения: категории и решения | `eng ls decisions`, `eng ls decisions ENG_british_unionism` |
| Решение: что вызывает, кто разблокирует | `eng ctx ENG_parliament_mission` |
| Мелкие определения | `eng ls dynmod`, `moddef`, `traits`, `opinion`, `mio`, `autonomy`, `faction`, `dec_cats` |
| Кто ссылается на идею/решение вне ENG | `eng hooks`, `eng refs <ID>` |

## Идеи

**Файл `common/ideas/Britain_ideas.txt`**: `ideas = { country = {…} hidden_ideas = {…} }`, секции размечены `### ИМЯ ###`.

- `country`: `BASE`, `Parliament`, `ARMY`, `Blair`, `CORBYN`, `Starmer`, `FOREIGN POLICY`, `Cameron`, `THERESA MAY`, `BORIS JOHNSON`, `BREXIT`, `LIBDEMS`, `FARAGE`.
- `hidden_ideas`: `ECONOMY`, `Military` и группы по лидерам (`Blair`, `Brown`, `MILIBAND`, `Corbyn`, `Howard`, `Cameron`, `THERESA MAY`, `BORIS JOHNSON`, `LIB DEMS`, `FARAGE`).
- Идеи эпохи Labour (Blair, Brown, Miliband, часть Corbyn/Starmer) лежат в одной секции `country:Blair`; идеи Truss в `country:BREXIT` и `hidden_ideas:THERESA MAY`. Соответствия: `../eng-router/references/branches.md`.

**ENG-кластеры в общих файлах** (ENG_-ключи идут компактными группами, `eng map` печатает диапазоны):

| Файл | Что внутри |
|---|---|
| `AA_Companies.txt` | компании: `ENG_<Company>_company`, `ENG_gb_energy` |
| `AA_Branches.txt` | ветки компаний/медиа: `ENG_<Company>_branch_idea` |
| `AA_laws_structures.txt` | госструктуры и законы: `ENG_bank_england_idea`, `ENG_hm_treasury_idea`, `ENG_fca_idea`… |
| `AA_laws_economic_special.txt` | одна ENG-идея |

Условия и доходы компаний читают общие файлы вне ENG: `00_GENERIC_scripted_effects.txt` (`has_idea = ENG_*_company`), `00_money_system.txt` (фарма, агросубсидии `ENG_state_agro_subs`), `00_money_scripted_localisation.txt`. Перед правкой или переименованием компании: `eng hooks --names`.

**Конвенции.** 130 из 351 идеи имеют `name = …`: ступени идеи (`ENG_act_2001_1`, `_2`) делят ключ локализации с базовой идеей. Картинка `picture = x` разворачивается в спрайт `GFX_idea_x` (в `MD_ideas_alt.gfx` и др.); `eng ctx` печатает `picture: x -> GFX_idea_x @ файл:строка` либо `спрайт не найден локально`. Почти у всех идей есть `modifier`; `allowed_civil_war` у 163, `cancel` у 105. Имя идеи часто совпадает с именем одноимённого фокуса (14 пар): `-k idea` / `-k focus` выбирает нужное.

## Решения

Файл `common/decisions/United Kingdom.txt`: 4 категории, 64 решения; категории описаны в `decisions/categories/united_kingdom_decision_categories.txt`.

| Категория | Решений | Что |
|---|---|---|
| `ENG_british_unionism` | 22 | аннексия SCO/WAS/NIR/IRE, пропаганда, финансирование, налоговые льготы, подавление ультранационалистов: **четвёрки решений с суффиксами `_SCO/_NIR/_IRE/_WAS`**; GUI `britih_unionism_gui` |
| `ENG_policy_category` («The Westminster») | 11 | национализации по регионам, `ENG_parliament_mission` (≈ 485 строк: голосование в парламенте), `ENG_boriska_naher_mission` (вотум недоверия), `ENG_waiting_for_autonomy_mission` |
| `ENG_economy_category` («The British Economy») | 11 | референдум по евро, нефтяные поля (Tyumen и др.), продажа фармы, банки |
| `ENG_foreign_policy_category` («Pax Britannica») | 20 | **таргетные решения; ID начинается с тега цели, а не с `ENG_`**: `SAU_sales_inf`, `JAP_aukus_expand`, `UKR_democracy_support`, `*_military_bases` |

Поэтому `grep ENG_` решения внешней политики не найдёт: `eng ls decisions ENG_foreign_policy_category` или `eng find <слова> -k decision`.

## Мелкие определения (всё под `common/`)

| Alias | Файл | Что |
|---|---|---|
| `dynmod` | `dynamic_modifiers/09_britain_dynamic_modifiers.txt` | NHS, фискальная автономия, Уэльс, мэр Лондона, английский парламент, региональные ассамблеи, SEZ |
| `moddef` | `modifier_definitions/ENG_modifier_definitions.txt` | `eng_lords_support_modifier`, `eng_commons_…`, `eng_backbenchers_…`, `unionism_from_modifiers` (регистрируются также в `synchronized_dynamic_tokens/MDC_tokens.txt`) |
| `traits` | `country_leader/ENG_traits.txt` | 4 трейта лидеров |
| `opinion` | `opinion_modifiers/United_Kingdom.txt` | ~40 opinion modifiers (имена в основном `eng_*`) |
| `mio` | `military_industrial_organization/organizations/MD_ENG_organizations.txt` | 8 MIO (BAE, QinetiQ, Thales, AgustaWestland) |
| `autonomy` | `autonomous_states/MDC_britain_autonomies.txt` | `autonomy_subject_of_kingdom` |
| `faction` | `factions/templates/99_ENG.txt` | шаблон CANZUK |

Правила содержания: `../tdf-country-content/references/decision-design.md`, `national-spirits.md`, `mio-and-equipment.md`. Составные духи: `../hoi4-nested-national-spirits/SKILL.md`.
