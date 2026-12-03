---
name: eng-systems
description: 'Wiring map of British mechanics: unionism, parliament and bills, leader switching, devolution/autonomy, economy and companies; which scripted effects, GUIs, on_actions, events, decisions, modifiers and localisation implement each, and who calls them. Use together with eng-router before changing or debugging any of these systems.'
---

# ENG: механики и их «проводка»

Механики разбросаны по десятку файлов; здесь для каждой: состояние, точки входа, кто вызывает, где интерфейс и текст. `eng` = `python3 -I skills/eng-router/scripts/eng_nav.py`. Свежие данные по любому имени: `eng ctx <имя>` и `eng refs <имя>`; кто снаружи ENG зависит от имени: `eng hooks --names`.

## Юнионизм (Шотландия, Уэльс, С. Ирландия, Ирландия)

- **Состояние.** У `SCO`, `WAS`, `NIR`, `IRE`: `level_of_unionism` (0–100) и `level_of_nationalism` (= 100 − unionism). У `ENG`: `general_level_of_unionism`, `ENG_controlled_countries`. Месячный дрейф: `base_unionism_change` = −2,5 плюс `unionism_from_stability` (ступени по стабильности) и `unionism_from_modifiers` (модификатор `unionism_from_modifiers`).
- **Эффекты** (`scripted_effects/99_ENG_scripted_effects..txt`): `ENG_british_unionism_calculate` (пересчёт всех четырёх, ≈ 140 строк), `ENG_british_unionism_change` (применить `level_of_unionism_change`, зажать в 0–100, показать tooltip), `ENG_british_unionism_monthly`.
- **Соглашение вызова `change`** (так сделаны все 29 вызовов в фокусах):

        SCO = {
            set_temp_variable = { level_of_unionism_change = 5 }
            ENG_british_unionism_change = yes
        }

  Оборачивающий scope: `SCO` / `WAS` / `NIR` / `IRE`. Забыть `set_temp_variable` значит изменить на мусор.
- **Кто вызывает.** `on_actions/99_ENG_on_actions.txt` (`on_startup`, `on_monthly_ENG`); общий `on_actions/00_on_actions.txt` (пять пар calculate+monthly); scripted GUI `britih_unionism_gui`; фокусы, события, решения категории `ENG_british_unionism`; общий `decisions/MDDC_Separatism.txt`.
- **Интерфейс:** scripted GUI `britih_unionism_gui` (в имени опечатка, это API), `interface/eng_scripted_gui.gui`; scripted loc `ENG_scripted_localisation.txt`.
- **События** `britain_unionism.*` (независимость, гражданская война); **решения** `ENG_british_unionism` (22, четвёрки с суффиксами `_SCO/_NIR/_IRE/_WAS`).
- **Текст:** в ENG-loc секции `Unionism Mehanic` и `Unionism Events` (в начале файла).

## Парламент и билли

- **Эффекты** (тот же файл): `ENG_parlament_support_calculate`, `ENG_lords_support_change`, `ENG_house_of_commons_support_change`, `ENG_backbenchers_support_change`, `ENG_voting_days_calculate`, `ENG_voting_chance_calculate`, `ENG_bills_update` (формирует `temp_british_bill_list`: набор доступных биллей зависит от действующего премьера), `ENG_parliament_random`.
- **Переменные:** `eng_lords_support_monthly`, `eng_commons_support_monthly`, `eng_backbenchers_support_monthly`, `ENG_vote_days_var`, `ENG_vote_chance_var`, `ENG_vote_house_of_commons_chance_var`, `ENG_vote_backbenchers_chance_var`, `ENG_chance_of_fail`, `ENG_event_counter_parliament`; флаг `ENG_vote_has_been_started`.
- **Модификаторы поддержки:** `eng_lords_support_modifier`, `eng_commons_support_modifier`, `eng_backbenchers_support_modifier` (определения в `modifier_definitions/ENG_modifier_definitions.txt`, регистрация в `synchronized_dynamic_tokens/MDC_tokens.txt`).
- **Кто вызывает:** `on_monthly_ENG`, история ENG (стартовый расчёт), GUI, решение `ENG_parliament_mission` («Voting in Parliament», ≈ 485 строк: вызывает `britain_parlament.4/.5`, `britain_blair.10`).
- **Интерфейс:** scripted GUI `british_parlament_open`, `british_parlament_window` (самое большое окно), `british_bill_selection_gui`; `interface/MDC_ENG_parlament.gui`, `british_parlament.gfx`; scripted loc `99_ENG_scripted_localisation.txt` (79 определений: в основном `ENG_<идея>_loc` — динамические числа в описаниях идей; плюс `british_bill_*`, `ENG_*_support_img`, `ENG_devolut_subsidy*`).
- **События** `britain_parlament.1–5`; **идеи** `country:Parliament`; **текст:** секции `Parlament` и `Parlament Events` ENG-loc.

## Смена лидеров

`set_leader_ENG` (`scripted_effects/ENG_political_leaders.txt`, ≈ 575 строк) ветвится по флагам `set_<идеология>` (conservatism, socialism, liberalism, `Neutral_*`, `Nat_*`, Monarchist, Communist, Caliphate…) и счётчикам `<идеология>_leader`, создаёт лидеров через `create_country_leader` (Howard → Cameron → …). **Явных вызовов в этом checkout нет**: это внешний механизм MD, не мёртвый код. Трейты: `country_leader/ENG_traits.txt`.

## Деволюция и автономия

Уровень автономии `autonomy_subject_of_kingdom` (`autonomous_states/MDC_britain_autonomies.txt`); истории `SCO`, `WAS`, `NIR`; теги в `common/country_tags/`; динамические модификаторы `ENG_scottish_fiscal`, `ENG_wales_autonomy`, `ENG_england_parliament`, `ENG_regional_assemblies_modifier`, `ENG_mayor_of_london_modifier`. Фокусы и события деволюции: ветки Blair и Brown (Richard Commission, Calman Commission, EVEL).

## Экономика и компании

`hidden_ideas:ECONOMY`, ENG-кластеры в `AA_Companies` / `AA_Branches` / `AA_laws_structures`, события `britain_economy` (23), решения `ENG_economy_category`, 8 MIO. Вне ENG: `00_yearly_effects.txt` (годовые `britain_economy.*`), `00_GENERIC_scripted_effects.txt` (проверки `ENG_*_company`), `00_money_system.txt` (фарма, агросубсидии). Подробнее и таблица файлов: `../eng-ideas-decisions/SKILL.md`.

## Миграция и армия

В конце ENG-loc: `Migration`, `Migration Tooltips`, `Economy Ideas/Tooltips`, `Army Ideas/Tooltips`. Идеи: `country:ARMY`, `hidden_ideas:Military`; события `britain_military`; opinion modifiers `eborders_*`, `mckinnon_*`, `migration_quotas`.

## Перед правкой любой механики

1. `eng ctx <эффект/GUI/модификатор>` и `eng refs <имя>`: все вызывающие, включая общие файлы.
2. Переименование и опечатки: только комплектом со всеми ссылками (`eng refs --loc`, `eng hooks`).
3. После правки `eng ls effects` / `eng ls sgui` (границы блоков должны остаться целыми) и аудит `tdf_audit.py . --tags ENG`.
