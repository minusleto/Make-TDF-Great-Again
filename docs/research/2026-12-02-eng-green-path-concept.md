# ENG: ветка Green Party — тезисный концепт пути (драфт 2, issue #17)

**Дата:** 2 декабря 2026 г., переработано 3 декабря.
**Статус:** концепт и драфт. Ни один игровой файл и реестр внешних ID не менялись; код читался на `main` @ `0d46881`, игра не запускалась.
**Курс (3 декабря):** ветка описывает, что зелёные делают у власти. Путь к власти не проектируется: вход, коалиция и порог выборов из драфта 1 (§4.2, вопрос 6) сняты. Жизнь партии вне власти — только флейвор без наград (раздел 8).
**Названия (решение 3 декабря):** существующие названия фокусов не меняются. Таблица 3.3 — заметки «к названию» (П1/П2), а не план переименования; предложенные в ней имена ниже служат рабочими метками, соответствие по ID — в 3.3. Новые фокусы (3.4) называем по правилам 3.2.
**Связь с драфтом 1:** [2026-12-01-eng-green-branch-concept.md](2026-12-01-eng-green-branch-concept.md) (дальше «драфт 1») даёт структуру, подсистемы A–F и вопросы 1–8. Его вердикты §4.5 описывают структуру и награды; названия уточнены здесь, в 3.3.
**Пометки для кодера (4 декабря):** [2026-12-04-eng-green-focus-notes.md](2026-12-04-eng-green-focus-notes.md) — по каждому из 39 узлов: что делает правительство зелёных и что примерно выдаёт игра (духи, события, решения, законы). Там же уточнения к этому драфту: привязка ступеней духов к узлам, `neutrality_drift`, развилка НАТО на уровне фокусов.
**Оговорка о чтении:** тексты читались через веб-инструмент, который пересказывает страницу, поэтому «не найдено» значит «не обнаружено при чтении». Пометки: **(текст)** прочитано в самом документе или на первичной странице; **(заголовок)** известно только название или заголовок в выдаче поиска; **(issue)** взято из исследования в issue #17 и мной не перепроверялось; ✎ авторское название, а не лозунг партии.

## Коротко

- **Фокусы:** 28 → около 39. Названия 28 существующих не меняются (3.3: 7 без замечаний, 21 с замечаниями, из них 8 уровня П1); добавляются 9 новых и 2 ступени развилки НАТО. Цепочку «И» предлагается перепривязать (3.1).
- **Нацдухи:** *Full* — 11 линий, 25 определений и 5 timed; *Core* — 5 линий, 13 определений и 3 timed (раздел 5).
- **События:** namespace `britain_greens`, *Full* 12 (*Core* 6), плюс 4 категории решений (раздел 6).
- **Переименование партии:** не нужно; название неизменно с 1985 года, в британских ветках нет ни одного `set_party_name` (раздел 7).
- **Флейвор вне власти:** 16 вех без наград — заявления, смена главы и устройства партии, результаты выборов (раздел 8).
- **Каркас:** пять разделов манифеста 2001 года «justice» (3.3).

## 1. Манифесты и официальная политика

| Год | Название | Чтение | Что важно для ветки |
|---|---|---|---|
| 1992 | *New Directions: The Path to a Green Britain Now* | (issue) | Выход из НАТО, отмена Trident, конверсия оборонки: линия 2001 года началась раньше |
| 1997 | *The Green Alternative for a Better Quality of Life* | (заголовок, каталог LSE по issue) | Текст не получен, пунктов не приписываю; 0,2% голосов (таблица Wikipedia) |
| 1999 | *Green Votes Count* (европейский) | (заголовок по issue) | Подходит для названия пакета выборов |
| 2001 | *Reach for the future*; разделы *A just economics* (с. 2), *The just society* (5), *Ecological justice* (8), *Securing justice globally* (12), *Democratic justice* (14) | (текст), заголовки сверены 2 декабря | Пять «justice» дают готовую структуру ветки (3.3); детали в драфте 1, §3.2 |
| 2005 | Название не подтверждено (issue: *The Real Choice for Real Change*); рамка кампании 2003–05: *Real Progress* | (текст) не открылся; запуск 12 апреля 2005 по блогу со ссылкой на BBC | Климат в центре; подоходный 50% свыше £50 тыс. и 60% свыше £100 тыс.; отмена National Insurance; эконалог вместо VAT; углеродный налог; LVT вместо Council Tax и business rates; выбросы −20% к 2010, −50% к 2020, −85% к 2030; 35-часовая неделя и конец opt-out от EU Working Time Directive; отказ от дорожной программы (£30 млрд), ядерного арсенала и ID-карт (£3 млрд на общинную полицию); NHS £90 млрд в год к 2008 |
| 2010 | *Fair is Worth Fighting For* | (заголовок по issue); страница «Jobs and a living wage» на сайте партии (текст) | Миллион рабочих и учебных мест, пакет £44 млрд; минимальная зарплата 60% от чистого среднего (около £8,10 в час); общинные банки, кредитные союзы, взаимные общества |
| 2015 | *For the common good*; гл. 1 *Governing for the Common Good*, гл. 2 *A Decent Livelihood: A One-Planet Economy* (с. 10) | (текст), три окна по списку тем | **Конституция и безопасность:** PR (с. 7), голосование с 16 (28), Лорды полностью избираемые по PR (59), письменная конституция с Bill of Rights (59), «Constitutional Convention led by citizens» (61), Assembly for Cornwall (60), «Decommission the Trident…» (7), «defensive defence» (71), НАТО по имени не найдено |
| 2015 | то же | то же | **Экономика и климат:** рельсы в госсобственность (7), публичный контроль над National Grid (22), «sectors of the economy on which we all depend» (58), сеть местных банков на базе RBS (47), 35-часовая неделя поэтапно (47), налог на богатство 2% с верхнего 1% (51), Robin Hood tax 0,1% (52), LVT вместо Council Tax и business rates «make preparations» (52), Basic Income: исследования в этом парламенте, полное введение в следующем (55), £10 в час к 2020 (7), 500 тыс. социальных домов за парламент и контроль аренды (7), отмена платы за обучение и списание долгов (7), соотношение зарплат 10:1 (7); выбросы до 10% от уровня 1990 к 2030 и ноль к 2050 (20), отказ от АЭС за десять лет, запрет фрекинга, закрытие угольных станций к 2023 (23), без новых полос в Хитроу и Гатвике (66), конец фабричного животноводства и барсучьего отстрела (16) |
| 2017–2024 | *A Confident and Caring Britain* / *Green Guarantee*; *If Not Now, When?*; *Real Hope. Real Change.* | драфт 1, §3.3 | Прожиточный минимум, налог на богатство, Green New Deal, net zero к 2030, вода и энергокомпании в госсобственность, НАТО остаётся и реформируется |

**Политика партии** (Policies for a Sustainable Society, раздел Public administration and government; крупная правка сентябрь 2007, последняя сентябрь 2021; текст):
- **Монархия:** PA600 «The monarchy shall cease to be an office of government. The legislative, executive and judicial roles of the monarch shall cease»; члены королевской семьи и пэры получают те же гражданские права и налоговые обязанности. PA455 упоминает «an apolitical Speaker, who would act as Head of State» (контекст не открывался). Crown Estate не найден. Shahrar Ali, 10.07.2015: «a clear commitment to divesting the monarchy of its legislative, executive and judicial roles»; упразднение не названо.
- **Выборы и Лорды:** PA304 AV+ для Вестминстера, PA305 STV для местных, PA303 (FPTP и Supplementary Vote не пропорциональны), PA302 голосование с 16, PA460–462 избираемая палата (пожизненные пэры остаются без права голоса, наследственные уходят), PA200 Constitutional Commission для письменной конституции, PA412 региональные конституционные конвенты. Термин *citizens' assemblies* не найден.

**Выводы.**
1. **Слои эпох.** 2001–2005: Citizen's Income, LVT, эконалоги, климатический график, независимость Шотландии и Уэльса по референдуму, выход из НАТО, 35 часов (2005). 2010–2015: рабочие места и прожиточный минимум, налог на богатство, Basic Income по этапам, конвент, Cornwall, отказ от АЭС. 2019–2024: Green New Deal, net zero к 2030, вода и энергокомпании в госсобственность, реформа НАТО.
2. **Монархия.** Официальная линия — лишить функций правления (2001 с. 16, PA600, Ali), а не упразднить. Республика только косвенна (PA455). Поэтому `ENG_green_monarchy` ближе к политике партии, а `ENG_final_nail_royalism` — игровая экстраполяция; передача имений не найдена.
3. **Выборы.** PSS называет AV+ (Вестминстер) и STV (местные); в игре есть `ENG_av_system`, `ENG_ams_system`, `ENG_stv_system`, `ENG_elected_house*`. Какая идея ближе к AV+, решать при реализации.
4. **Формулы, пригодные для названий:** *Reach for the future*, *Real Progress*, *Fair is Worth Fighting For*, *For the common good*, *Governing for the Common Good*, *A Decent Livelihood: A One-Planet Economy*, *Green Guarantee*, *If Not Now, When?*, *Real Hope. Real Change.*, *Bringing Nature Back to Life*. *Green New Deal* — рамка 2019 года (в 2015 не найдена); отчёт 2008 года известен только по заголовку поиска. Поправка к драфту 1, §3.5: *one-planet economy* в манифесте 2015 найдено.
5. **Не использовать как «партийное»:** *people not corporations*, республику, citizens' assemblies (ближайшее: «Constitutional Convention led by citizens», 2015, и PA412), «legal personhood» животных, Crown Estate.

## 2. Как устроены другие политветки Британии

Счёт по `United Kingdom_Focus_Tree.txt` и `Britain.txt`: идеи — вызовы `add_ideas` и `swap_ideas` в наградах (оценка сверху для новых определений), события — вызовы в наградах / всего в namespace.

| Ветка (корень) | Фокусов | Идей: add / swap | События | Заметки |
|---|---|---|---|---|
| Blair (`ENG_blair_prem`) | 36 | 11 / 5 | 7 / 12 | смена власти, Lords, devolution, NHS |
| Brown (`ENG_brown_speach`) | 34 | 8 / 6 | 10 / 16 | комиссии, референдумы, Lords |
| Miliband (`ENG_red_ed`) | 32 | 6 / 10 | 6 / 6 | «Citizens' Assemblies», «Mansion Tax», «The Living Wage Concept», «OMOV to the Absolute», «The Green Transition Project» (награда прибавляет партии 17 +0.05 популярности); корень по лидеру |
| Corbyn (`ENG_hurricane_of_change`) | 31 | 8 / 13 | 3 / 3 | «Renationalise British Rail», «Offshore Green Revolution», «Free Education», «Bypass City of London»; корень по лидеру |
| Starmer (`ENG_starmageddon`) | 31 | 11 / 17 | 3 / 3 | «Lower Voting Age», «Nationalisation of Railways»; корень по лидеру |
| Lib Dem (`ENG_freedom_justice_honesty`) | 40 | 8 / 8 | 2 / 2 | корень по партии (`western_liberals_are_in_power`); «The End of First-Past-the-Post», «Regional Assemblies of England»; `ENG_libdems_politic` |
| Boris (`ENG_back_boris`) | 43 | 4 / 19 | 11 / 13 | |
| May (`ENG_strong_stable`) | 46 | 9 / 21 | 4 / 4 | |
| Truss (`ENG_growth_growth_growth`) | 40 | 6 / 24 | 5 / 5 | |
| **Green** (`ENG_green_england_wales`) | **28** | **0 / 0** | **0 / 0** | только `log`; как и ещё четыре каркаса: `ENG_take_back_control` (52), `ENG_britain_road_socialism` (42), `ENG_standing_up_great_britain` (42), `ENG_neo_royalism` (41) |

1. **Скелет полной ветки:** корень, привязанный к партии (LD) или к лидеру (`has_country_leader` с `ruling_only = yes` у Miliband, Corbyn, Starmer) → награда корня запускает стартовое событие (`britain_libdems.1`: +75 PP, прирост популярности партии 0,10, `ENG_libdems_politic`; у LD в награде корня ещё скрытая смена правящей партии внутри группы) → 3–5 опор → ступени духа через `swap_ideas` → события-развилки. Образец партийного духа — `ENG_libdems_politic`: малые `political_power_factor` и `stability_factor`, дрейф группы, `cancel` при уходе из власти; имена вида «Liberal Democrat Policy», «New Labour Policy». Зелёные уже гейтятся партией, поэтому смена правящей партии им не нужна.
2. **Масштаб:** у полных веток 14–32 определения идей и 2–16 событий (медиана около 23 и 5–6). Зелёные ниже любой.
3. **Имена:** корень — цветной слоган или имя (`§tBlair's Premiership§!`, `§YFreedom Justice Honesty§!`, `§2Growth, growth, growth§!`, `§tStarmageddon§!`), дальше реальные акты и комиссии (Civil Partnership Act, Freedom of Information Act, Government of Wales Act, Gender Recognition Act, Scotland Act, Electoral Reform Act, The Richard Commission, The Calman Commission, The AV Referendum) и редкие шутки (Goat Government, Starmageddon, Cold War Against the Blairites). Имена зелёных «Fair and Green X» из этого ряда выбиваются, префикса цвета у корня нет.
4. **Парламент и союз:** законы Blair, Brown, LD и Starmer двигают `ENG_*_support_change`, unionism и NHS-переменные; радикальные законы зелёных должны стоить так же.
5. **Переименований партий в Британии нет:** `set_party_name` в проекте встречается только в `Kazakhstan.txt`.
6. **Пересечения с уже существующим** (локализация и дерево, 2–3 декабря). Близкие названия: «Regional Assemblies of England» (LD) и `regional_self_governance`; «Tear Down Barriers to Marriage» (LD; награда `set_nato_gay_world = yes`, описания в локализации нет) и `recognise_lgbt_trans`; «Strip the Windsors of the Crown» и «Leave NATO» (каркас коммунистов), «Bid Farewell to NATO» (Farage) — по теме с монархией и НАТО. Пересечение наград: возраст голосования 16 уже снижают «Lower Voting Age» (Starmer, `ENG_lower_voting_age`) и «Lower the Voting Age» (LD, `ENG_lower_voting_age_1`), обе двигают популярность партий и порог выборов (+0.02); «Nationalisation of Railways» (Starmer) и «Renationalise British Rail» (Corbyn) — с национализациями зелёных; «Offshore Green Revolution», «Free Education», «Bypass City of London» (Corbyn) — с ветровой энергетикой, платой за обучение и общинными банками; «The Living Wage Concept» (Miliband) и `ENG_living_wage_idea*` — с прожиточным минимумом. Конфликт ключей: `ENG_green_transition` уже есть в локализации («Green Transition»; определения идеи в `mdredux/` нет, возможно во внешнем файле), поэтому дух зелёных назван `ENG_greens_new_deal`. Везде нужны различимые названия, защита `has_completed_focus` от двойной награды и `swap_ideas` вместо второго духа.

## 3. Названия 28 фокусов

### 3.1 Находка 9: ветка — одна обязательная цепочка

Почти все `prerequisite` зелёных — отдельные блоки, то есть «И»; исключения только `human_rights_act` и `revolution_westminster` (ИЛИ из `green_monarchy` и `public_enemy_ecology`). Финал `ENG_safe_world_no_violence` требует `blooming_england` И `confederation_british_isles`; конфедерация требует `final_nail_royalism` И `regional_self_governance`; `final_nail_royalism` требует только `animal_rights`, а тот — `ecology_above_all` И `human_rights_act`. Расчёт по дереву скриптом, не игрой: в графе финалу предшествуют 26 фокусов (все, кроме `massive_nationalisation`); пара `green_monarchy`/`public_enemy_ecology` взаимоисключающая и взаимозаменяемая по ИЛИ, поэтому игрок проходит 25 фокусов перед финалом. Следствия: «развилка» монархии ничего не меняет (оба пути ведут к тем же двум фокусам), республика и конфедерация обязательны для финала, `massive_nationalisation` — единственный лист кроме финала. Прочие странные связи: образование растёт из `eco_cities`, `land_of_windmills` требует образование И `no_loopholes`, `ecology_above_all` растёт из `cooperation_over_profit`, республика из `animal_rights`, `recognise_lgbt_trans` из `gig_workers_rights`. Перепривязку по темам делать на шаге 3 плана драфта 1.

### 3.2 Правила нейминга

Применяются к новым фокусам (3.4) и к замечаниям 3.3; существующие названия остаются как есть.

1. Корень и опоры берут формулы самой партии (раздел 1, п. 4), остальное — суть инструмента, а не прилагательное: «Fair and Green X» ничего не обещает.
2. Реальные политики и акты предпочтительнее выдумок; выдуманное помечено ✎ и не должно выдаваться за лозунг партии.
3. Один-два каламбура в духе проекта допустимы, если за ними стоит реальная политика.
4. Корень получает цветной префикс по принятой палитре (у других: `§t`, `§Y`, `§2`; для зелёных подойдёт `§G`, если не занят).
5. Приоритет: **П1** исправляет неточность или логическую ошибку, **П2** стиль. Все ID остаются прежними.
6. Название не должно повторять уже существующее в британском дереве (2, п. 6).

### 3.3 Вердикты

Решение 3 декабря: названия остаются прежними. Столбец «Предложение» — заметка «к названию», а не задача; уровень П1 стоит учесть в описаниях и наградах.

| ID (без `ENG_`) | Сейчас | Пр. | Предложение | Основание |
|---|---|---|---|---|
| `green_england_wales` | Green England and Wales | П2 | «Reach for the Future» | обложка 2001 (текст); награда корня запускает `.1`; партию назвать в описании. Для слоя 2015+ допустимо «For the Common Good» |
| `fair_green_society` | Fair and Green Society | П2 | «The Just Society» | раздел 2001, с. 5 |
| `fair_green_economy` | Fair and Green Economy | П2 | «A Just Economics» | раздел 2001, с. 2 |
| `fair_green_politics` | Fair and Green Politics | П2 | «Democratic Justice» | раздел 2001, с. 14 |
| `green_minimum_wage` | Green Minimum Wage | П2 | «A Living Wage for All» ✎ | 2015, с. 7 (£10 к 2020); 2010 (60% от чистого среднего); не путать с `ENG_living_wage_idea*` и «The Living Wage Concept» у Miliband |
| `eco_cities` | Eco-Cities | — | оставить | 2005: отказ от дорожной программы (£30 млрд); остальное описание манифестами здесь не подтверждалось |
| `fair_taxation` | Fair Taxation of Landowners and Corporations | П2 | «Land Value Tax» | LVT в 2001, 2005, 2015 (с. 52), 2024; название описывает инструмент |
| `cooperation_over_profit` | Cooperation Over Profit | — | оставить | 2001 кооперативы и общинные банки; 2015 фонд кооперативов (с. 49) |
| `green_monarchy` | Green Monarchy | **П1** | «Divest the Crown» ✎ | Ali 2015, PA600, 2001 с. 16; нынешнее имя читается как «экологичный король», а текст про имения не подтверждён; рядом «Strip the Windsors of the Crown» у коммунистов — название отличается |
| `public_enemy_ecology` | Public Enemy of Ecology | **П1** | «The Polluter Pays» ✎ | общий принцип эконалогов (2001, 2005: углеродный налог и эконалог вместо VAT); «враги народа» и экспроприация не подтверждены. Выйти из исключения с монархией |
| `gig_workers_rights` | Gig Workers' Rights | — | оставить как слой 2010-х | для слоя 2001: участие работников в управлении (с. 4) |
| `affordable_eco_education` | Affordable Eco-Education | П2 | «End Tuition Fees» | 2015, с. 7 («End tuition fees and cancel student debt»); 2001, с. 6; у Corbyn «Free Education», у Miliband «Reducing Tuition Fees» |
| `no_loopholes` | No Loopholes | — | оставить | 2015, с. 7: «crack down vigorously on tax avoidance and evasion» |
| `ecology_above_all` | Ecology Above All | **П1** | «If Not Now, When?» | заголовок 2019; «whatever the economic cost» противоречит рамке «справедливость + экология» всех манифестов |
| `human_rights_act` | Human Rights Act | — | оставить; слой 2024 «Defend the Human Rights Act» | 2024: защита Human Rights Act (драфт 1, §3.3); HRA и ЕКПЧ по имени в 2001 и 2015 не найдены |
| `revolution_westminster` | Revolution in Westminster | **П1** | «Green Votes Count» | заголовок 1999; пакет PR, избираемой палаты и 16 лет (PA300–305, PA460–462); децентрализация остаётся за советами и регионами; возраст 16 пересекается с «Lower Voting Age» (Starmer) и «Lower the Voting Age» (LD) |
| `recognise_lgbt_trans` | Recognise LGBT and Transgender Rights | — | оставить | 2001, с. 16 (брак); 2015, с. 26 (помилование); трансправа в прочитанных 2001 и 2015 не найдены, поэтому «self-identification» в описании — поздний слой. Кандидат «Equal Marriage» ✎ снят: в ветке LD уже есть «Tear Down Barriers to Marriage» |
| `land_of_windmills` | The Land of Winning Windmills | П2 | «Land of Wind and Glory» ✎ | игра слов в духе проекта; 2001: 25% возобновляемой к 2010; у Corbyn «Offshore Green Revolution» |
| `massive_nationalisation` | Massive Nationalisation Programme | П2 | «Back into Public Ownership» | 2015, с. 7 и 58; «Massive» звучит карикатурно; рельсы уже национализируют Starmer и Corbyn |
| `animal_rights` | Constitutional Animal Rights | **П1** | «End Factory Farming» | 2001, 2015 (с. 16), 2024; «legal personhood» не найдена |
| `strengthen_councils` | Strengthen English Councils | П2 | «Set Councils Free» ✎ | 2015, с. 7: «set democratically elected local authorities free» |
| `synergy_equality_ecology` | Synergy, Equality, Ecology | П2 | «Ecological Justice» | раздел 2001, с. 8; мост между социальной и экологической линиями |
| `ethical_farming` | Ethical Farming | — | оставить | 2001: 30% органики, запрет ГМО; 2015: мораторий на ГМО (с. 15) |
| `final_nail_royalism` | The Final Nail in Royalism's Coffin | **П1** | «An Apolitical Head of State» ✎, помечено сценарием | PA455 (контекст не открывался) и PA600; республики в манифестах нет |
| `regional_self_governance` | Regional Self-Governance | П2 | «Assemblies for the Regions» ✎ | 2001, с. 15 (по PR); слишком близко к «Regional Assemblies of England» (LD), при реализации развести названия |
| `blooming_england` | Blooming England | П2 | «Bringing Nature Back to Life» | раздел 2024; «England» исключает Уэльс |
| `confederation_british_isles` | Confederation of the British Isles | **П1** | «Council of the Isles» ✎, помечено сценарием | в манифестах нет; опора — British–Irish Council по соглашению 1998 года (не сверялось); «British Isles» в Ирландии оспаривается |
| `safe_world_no_violence` | Safe World Without Violence | **П1** | «Securing Justice Globally» + развилка | 2001, с. 12: НАТО «a destabilising relic of the cold war and should be disbanded», «immediately decommission her nuclear weapons»; 2024: остаться и реформировать |

Итог: без замечаний 7, с замечаниями 21 (П1 — 8, П2 — 13), переименований нет. «Final Nail» и «Confederation» остаются сценарными: в описании это стоит честно пометить.

### 3.4 Что добавить

| Название | Основание | Инструмент | Куда |
|---|---|---|---|
| «Citizen's Income» | 2001 с. 2; 2015 с. 55 (исследования, затем введение) | событие `.3`, дух в 2 ступени | под The Just Society |
| «A Constitutional Convention» | 2015 с. 61 («led by citizens»), PA200, PA412 | событие `.5`, timed-дух | после Green Votes Count |
| «An Assembly for Cornwall» | 2015 с. 60 | решение в категории деволюции, событие `.10` | после Assemblies for the Regions |
| «A 35-Hour Week» | 2005 (блог), 2015 с. 47 | постоянный дух с ценой | под A Living Wage for All |
| «Homes for All» ✎ | 2001 (не менее 100 тыс. в год), 2015 (500 тыс. за парламент, контроль аренды), 2024 (150 тыс. в год) | дух в 2 ступени и решения поверх `ENG_accel_build_house` | под The Just Society |
| «Community Banks» ✎ | 2001 общинные банки; 2015 с. 47 (сеть на базе RBS) | решение и дух | после Cooperation Over Profit |
| «Robin Hood Tax» | 2001 (налог Тобина 0,25%), 2015 с. 52 (0,1%) | эффект казны | рядом с Land Value Tax |
| «No New Runways» ✎ | 2015 с. 66 (Хитроу, Гатвик, ночные полёты); 2005: налог на авиаперелёты | решение, дилемма в событии `.2` | в Polluter Pays |
| «Scrap Trident» | 2001 с. 12, 2015 с. 7, 2024 (ДЗЯО) | событие `.11`, общая ступень перед развилкой НАТО | в Securing Justice Globally |

Плюс две развилочные ступени финала: «A Neutral Britain» (линия 2001) и «Reform NATO» (линия 2024). Итог: 28 → около 39 фокусов, как у LD (40) и Boris (43). Как до сих пор, каждый новый фокус обязан нести инструмент и подтверждённую награду.

## 4. Концепт тезисами

1. **Идея — «справедливость плюс экология».** Рамки партии: *Fair is Worth Fighting For*, *For the common good*, *Fairer, Greener*. «Экология превыше всего» ей чужда.
2. **Граница ветки.** Ветка о том, что зелёные делают у власти. Корень остаётся как в дереве (`available = { neutrality_neutral_green_are_in_power = yes }`), его награда запускает событие `.1`, как корень LD запускает `britain_libdems.1`. Как партия пришла к власти, не проектируется; всё, что с ней происходит вне власти, — флейвор без наград (раздел 8).
3. **Каркас — пять «justice».** Три опоры (Just Society, Just Economics, Democratic Justice), мост Ecological Justice, финал Securing Justice Globally: названия разделов манифеста 2001 года.
4. **Правительство и конференция.** Политику партии утверждают члены на конференции, манифест — лишь Policy Statement. Подсистема G: одна переменная вида `eng_*_sup` («чистота против прагматики»), событие `.2`, timed-дух `ENG_conference_mandate`; зелёный аналог «Compromise with the Backbenchers» (`ENG_compromise_backbenchers`).
5. **Реформы — законы с ценой в парламенте.** «Green Votes Count», конвент, национализации и налог на богатство двигают поддержку Commons, Lords и заднескамеечников через `ENG_house_of_commons_support_change`, `ENG_lords_support_change`, `ENG_backbenchers_support_change` (описаны в вики, `effects/unique.md`), как законы Blair, Brown, LD и Starmer.
6. **Дилеммы власти вместо бонусов:** АЭС против дефицита энергии, налог на богатство против бегства капитала, Хитроу, национализации против бюджета, Trident и НАТО против безопасности.
7. **Развилки реальные:** монархия (Divest the Crown ↔ An Apolitical Head of State; исключение `green_monarchy` ↔ `public_enemy_ecology` снять, драфт 1, §4.3), НАТО (A Neutral Britain ↔ Reform NATO), союз (Scotland and Wales Decide ↔ Council of the Isles), Citizen's Income (пилот ↔ полное введение). Цепочку «И» из 3.1 пересобрать, чтобы финал не требовал всего.
8. **Награды — инструменты:** решения (4 категории), события с выбором, духи-ступени; числа модификаторов только после проверки существующих идей (2, п. 6).
9. **Слои эпох (необязательно):** три слоя (2000–2007, 2008–2016, 2017–2026) через несколько блоков `desc` с `trigger = { date > … }` в `.1` и в событиях-развилках; от слоя зависят тексты и сила наград, а не структура.
10. **Вне власти — флейвор:** 16 вех без наград; срабатывают, пока партия не в правительстве и не в коалиции (раздел 8).

## 5. Нацдухи

**Сколько:** *Full* (A–G) — 11 линий, 25 определений и 5 timed (30 всего: верхняя часть диапазона 14–32 у полных веток). *Core* — линии 1, 2, 5, 6, 7: 5 линий, 13 определений и 3 timed (16 всего). Предварительные ID в `mdredux/` не заняты (внешние файлы не сверялись); названия ступеней взяты из раздела 1, модификаторы не фиксируются.

| № | ID (предл.) | Название и ступени | Подсистема и опора | Опр. | Core |
|---|---|---|---|---|---|
| 1 | `ENG_greens_politic` (+`_1`…`_3`) | «Green Party Policy»; ступени за опоры | образец `ENG_libdems_politic`; `cancel` при `neutrality_neutral_green_are_not_in_power` | 4 | ✓ |
| 2 | `ENG_greens_new_deal` | «Green Jobs» → «Green New Deal» → «One-Planet Economy» | A; 2010, 2008 и 2019, 2015 гл. 2 | 3 | ✓ |
| 3 | `ENG_eco_taxation` | «Eco-Taxation» → «Carbon Tax» | A; 2001, 2005, 2024 | 2 | |
| 4 | `ENG_common_ownership` | «Common Ownership» → «Back into Public Ownership» | B | 2 | |
| 5 | `ENG_cooperative_economy` | «Cooperative Economy» → «Community Banks» | C | 2 | ✓ |
| 6 | `ENG_citizens_income` | «Citizen's Income Pilot» → «Citizen's Income» | C; 2001, 2015 | 2 | ✓ |
| 7 | `ENG_homes_for_all` | «Homes for All» в 2 ступени | C; `ENG_accel_build_house` | 2 | ✓ |
| 8 | `ENG_shorter_week` | «35-Hour Week» | C; 2005, 2015 | 1 | |
| 9 | `ENG_nature_restoration` | «Bringing Nature Back to Life» в 3 ступени | E | 3 | |
| 10 | `ENG_regions_councils` | «Set Councils Free» → «Regional Assemblies» | F; сверить с `ENG_federative_state` | 2 | |
| 11 | `ENG_neutral_britain` / `ENG_reformed_nato` | взаимоисключающие, активна одна | финальная развилка | 2 | |

Timed: `ENG_conference_mandate` (событие `.2`), `ENG_constitutional_convention_idea` (`.5`), `ENG_energy_gap` (минус, `.4`) — в *Core*; `ENG_capital_flight` (минус, `.7`) и `ENG_peace_dividend` (плюс, после Scrap Trident, `.11`) — только в *Full*. Не дублировать существующее: `ENG_green_paper_idea` («The Governance of Britain», «зелёная бумага», а не зелёные), `ENG_accel_build_house`, `ENG_living_wage_idea*`, `ENG_federative_state`, `ENG_av_system`/`ams`/`stv`, `ENG_omov_idea`, `ENG_citizens_ass`, `ENG_*_house*`; надстраивать, а не заменять. Иконки идей — плейсхолдеры с `#TODO`.

## 6. События и решения

Новый namespace `britain_greens` (по образцу `britain_libdems`; в `Britain.txt` сейчас 17 namespace, зелёных среди них нет). *Core* — `.1`–`.6`, *Full* — `.1`–`.12`; для сравнения Blair 12, Brown 16, Boris 13, LD 2, Starmer 3, Corbyn 3.

| ID | Название ✎ | Когда | Выбор | Якорь |
|---|---|---|---|---|
| `.1` | The Greens Take Power | награда корня | слой эпохи (варианты `desc`), +75 PP, `ENG_greens_politic` | образец `britain_libdems.1` (+75 PP, прирост популярности партии, партийный дух) |
| `.2` | The Conference and the Cabinet | перед компромиссами (АЭС, Хитроу), повторяемое | следовать конференции ↔ компромисс кабинета | PSS утверждают члены |
| `.3` | Citizen's Income: Pilot or Plan? | после фокуса | исследование / пилот / полное введение | 2001 с. 2; 2015 с. 55 |
| `.4` | Phase-Out and the Energy Gap | после A | закрыть АЭС по графику ↔ продлить | 2001; 2015 с. 23 |
| `.5` | The Convention Sits | после Votes Count | AV+ ↔ STV, избираемая палата, 16 лет (если не выполнен `ENG_lower_voting_age` или `ENG_lower_voting_age_1`), письменная конституция | PA300–305, PA460–462, PA200 |
| `.6` | The Crown | после Divest the Crown | церемониальная Корона ↔ An Apolitical Head of State (сценарий) | 2001 с. 16; PA600; PA455 |
| `.7` | The Wealth Tax | после LVT | 2% с верхнего 1% / 1% свыше £10 млн и 2% свыше £1 млрд / отказ | 2015 с. 51; 2024 |
| `.8` | Back into Public Hands | после ownership | порядок: сеть, рельсы, вода, банки | 2015 с. 7, 22, 58 |
| `.9` | Scotland and Wales Decide | после Assemblies | референдум при одобрении; связь с `britain_unionism` | 2001 с. 15; 2024 |
| `.10` | An Assembly for Cornwall | после фокуса | автономия Cornwall ↔ общие региональные ассамблеи | 2015 с. 60 |
| `.11` | Scrap Trident | после фокуса | вывести ↔ отложить; `ENG_peace_dividend` | 2001 с. 12; 2015 с. 7 |
| `.12` | Leave NATO or Reform It? | финал | A Neutral Britain ↔ Reform NATO | 2001 с. 12; 2024; 2015 с. 71 |

В `.5` порог выборов — только вариант: в Британии `modify_election_threshold` уже вызывают `ENG_lower_voting_age` и `ENG_lower_voting_age_1` (по +0.02) и `ENG_deal_devil` (−0.01), знак `threshold_change` без внешнего файла не подтверждён.

**Решения:** четыре категории по образцу `ENG_policy_category`, около 14–18 решений в *Full* (в *Core* только первая): `ENG_green_industry_category` (сети, накопители, утепление, транспорт; `highlight_states`), `ENG_green_ownership_category` (рельсы, сеть, вода, банки, как национализации по штатам), `ENG_green_nature_category` (болота, леса, моря, почвы), `ENG_green_devolution_category` (Cornwall, регионы, SCO/WAS, связь с `ENG_british_unionism`). ID предварительные и не совпадают с ID духов: ключи локализации общие. Видимость — `neutrality_neutral_green_are_in_power = yes`.

## 7. Переименования партии

- **Факты:** в британских ветках `set_party_name` нет (в проекте он только в `Kazakhstan.txt`); основной метод проекта — блоки `defined_text` с условиями и `update_party_name` во внешних файлах; имя `Neutral_green` для Британии задаётся во внешней локализации, в репозитории его нет. Название партии не менялось с 1985 года (Ecology Party → Green Party, драфт 1, §3.1); менялось только устройство руководства (раздел 8, строки 6, 10, 15).
- **Рекомендация: не переименовывать.** Необязательно: (1) «Green Party of England and Wales» в `long_name`, если база даёт только «Green Party»; (2) титул главы по эпохе — в тексте событий раздела 8, без механики; (3) сценарное имя для конфедерации («Council of the Isles»), только если вы согласуете этот сценарий и пометку «игровое».
- Для варианта (1) или (3) нужен `defined_text` британских партий (раздел 9).

## 8. Флейвор вне власти

События-вехи для периода, пока зелёные не у власти: заявления, смена главы и устройства партии, результаты выборов. Наград нет. ✓ в таблице — ядро: статус «(текст)», данные можно брать без повторной сверки.

| № | Дата | Тип | Что было (статус) | Как подать | ✓ |
|---|---|---|---|---|---|
| 1 | 4.5.2000 | результат | Лондонская ассамблея: 3 места по общелондонскому списку (Jones, Johnson, Anderson), 11,1% (183 910); (текст), драфт 1, §3.1, два источника | «Three Greens at City Hall» | ✓ |
| 2 | весна 2001 | заявление | манифест *Reach for the future*: «NATO is a destabilising relic of the cold war and should be disbanded» (с. 12); (текст) | «A Destabilising Relic»; готовит развилку финала | ✓ |
| 3 | 2003–04 | ребрендинг | кампания *Real Progress*; The Times: «sharp suits» вместо «beards, sandals and nut cutlets»; (текст, Wikipedia) | «Sharp Suits» | ✓ |
| 4 | 9.7.2004 | утрата | умер Mike Woodin (1965–2004), «велосипедные» похороны в Оксфорде; (текст, Wikipedia); чувствительно | необязательно: одна опция, нейтральный тон | |
| 5 | 2005 | заявление, результат | запуск манифеста 12.4.2005 (блог со ссылкой на BBC); первое преодоление 1% на всеобщих выборах, около 258 тыс. (таблица Wikipedia) | «The 2005 Manifesto», малое | |
| 6 | 2007–08 | устройство | референдум 2007 (73% «за»); Caroline Lucas — первая Leader, сентябрь 2008; (текст), драфт 1, §3.1 | «Principal Speakers or a Leader?»: хроника, выбор принадлежал членам партии | ✓ |
| 7 | июль 2008 | заявление | отчёт *A Green New Deal*; (заголовок) | малое; даёт имя ступени духа | |
| 8 | 6.5.2010 | результат | Brighton Pavilion: Lucas 16 238 (31,3%), Nancy Platts (Labour) 14 986, большинство 1 252; среди восьми кандидатов партия CURE, 61 голос; (текст, реестр парламента) | «The First Green MP» | ✓ |
| 9 | 2011–15 | результат | первая зелёная администрация совета Brighton & Hove; (заголовок) | «Governing Pains», только после проверки | |
| 10 | 2012–2021 | глава | Natalie Bennett (2012); сопредседатели: Lucas и Bartley (2016), Berry и Bartley (2018), Denyer и Ramsay (2021); (issue, имена и даты не сверены) | одно событие на смену, без выбора | |
| 11 | 2015 | результат | 3,8% голосов, один депутат; (текст, таблица Wikipedia) | малое | |
| 12 | 10.7.2015 | заявление | Shahrar Ali: «a clear commitment to divesting the monarchy of its legislative, executive and judicial roles»; (текст) | «The Crown Question»; готовит «Divest the Crown» | ✓ |
| 13 | 7.11.2019 | пакт | *Unite to Remain* (Lib Dems, Greens, Plaid) в 60 округах; (заголовок) | малое, только после проверки | |
| 14 | 4.7.2024 | результат | четыре депутата; (таблица Wikipedia); имена Denyer, Ramsay, Berry, Chowns — из памяти, не сверены | «Four MPs» | ✓ |
| 15 | 2.9.2025 | глава | Polanski избран Leader: 20 411 против 3 705; (issue) | событие смены главы | |
| 16 | 26.2.2026 | результат | Gorton and Denton: Hannah Spencer 14 980 (40,6%), Reform UK 10 578, Labour 9 364, большинство 4 402, «gain from Labour»; (текст, реестр парламента) | «The By-Election» | ✓ |

Май 2026 (местные выборы, «Green gains») не использовать: числа не проверены. Антивоенная кампания 2003 года (Ирак, issue) отдельным событием не предлагается: сверить с `britain_foreign`.

**Правила.**
- Namespace `britain_greens_flavour`, `country_event` с `tag = ENG`. Условие: окно в 10–30 дней вокруг даты и `neutrality_neutral_green_not_in_power_or_coalition = yes`, `fire_only_once = yes`. Само срабатывание по образцу `Poland.txt` (`date > …` и `mean_time_to_happen`), не `is_triggered_only`: датированные события `Russia.txt` — `is_triggered_only`, а кто их вызывает, из репозитория не видно (каталога `on_actions` нет). Если на дату партия у власти или в коалиции, событие не срабатывает и позже не нагоняется.
- Одна опция, без наград и модификаторов; текст не обещает последствий. Подпись опции — по смыслу события (как `britain_libdems.1.a`). Показывать можно только игроку (`is_ai = no`).
- Реальным людям вымышленных цитат не приписывать; только документированные формулировки, цитаты до 20 слов. Чувствительные события (Woodin) — нейтральный тон и ваше решение.

**Флейвор для описаний.**
- Главы партии: две Principal Speakers, мужчина и женщина; на 1 января 2000 года — Mike Woodin и Margaret Wright (Wikipedia; некролог Wright на сайте партии: 1999–2003). До 2007 года в Philosophical Basis: «The Green Party does not have an individual leader» (issue).
- Реформа «Green 2000» (1991): 30-местный Party Council заменён 11-местным Executive (issue); в 1989 году около 15% на европейских выборах и ни одного мандата.
- Цитаты, пригодные для описаний (до 20 слов): 2001, с. 12 «NATO is a destabilising relic of the cold war and should be disbanded»; 2015, с. 8 «Imagine a government that believes in the common good»; с. 47 «Phase in a 35-hour week»; с. 60 «Create an Assembly for Cornwall, with similar powers to the Welsh Assembly»; с. 23 «Phase out nuclear power within ten years».
- Среди восьми кандидатов Brighton Pavilion 2010 была партия CURE («Citizens for Undead Rights and Equality», 61 голос): годится для шуточной строки в описании события 8.

## 9. Что нужно от вас

**Файлы** (в репозитории их нет; по правилам `AGENTS.md` определения не выдумываю):
1. Определение `ENG_british_unionism_change`: оно вызывается в дереве, но в вики не описано и в `external-dependencies.json` отсутствует; нужно для событий `.9`, `.10` и решений деволюции. Эффекты парламента (`ENG_house_of_commons_support_change`, `ENG_lords_support_change`, `ENG_backbenchers_support_change`) описаны в вики, их файл не нужен.
2. Спрайты или подтверждение, что `ENG_green_start`, иконки духов и картинки событий — плейсхолдеры с `#TODO`.
3. По желанию: `defined_text` и локализация имён британских партий (только для варианта 1 или 3 из раздела 7).
4. Только если «Green Votes Count» будет менять порог выборов: определение `modify_election_threshold` (знак `threshold_change` в вики не уточнён).

**Решения** (дополняют 1–8 драфта 1; вопрос 6 снят, по вопросу 4 доступность остаётся как в дереве, без привязки к лидеру): (9) ограничиться *Core* или идти в *Full*; (10) каркас из пяти «justice» (3 опоры, мост, финал) или прежние три опоры; (11) не переименовывать партию; (12) нужно ли мемориальное событие по Woodin; (13) названия новых фокусов из 3.4 (✎): ваши или согласие на предложенные; ✎-имена из 3.3 больше не обсуждаем; (14) флейвор: все 16 вех, только 8 проверенных (✓) или без флейвора, и показывать ли его только игроку; (15) как понимать «смену партии»: смена главы и устройства (принято по умолчанию) или ещё переходы депутатов и советников из других партий (тогда назовите, какие).

## 10. Источники (прочитаны 2 декабря 2026)

Манифесты и политика партии:
- [2015, *For the common good* (Lancaster UCREL, PDF)](https://ucrel.lancs.ac.uk/wmatrix/ukmanifestos2015/localpdf/Green.pdf)
- [2001, *Reach for the future* (PDF, заголовки и цитаты сверены)](https://www.greenhousethinktank.org/static/2017/2001_General_Election_manifesto.pdf)
- [Policies for a Sustainable Society: Public administration and government](https://policy.greenparty.org.uk/policy/public-administration-and-government/)
- [Shahrar Ali о монархии, 10.07.2015](https://www.greenparty.org.uk/news/2015/07/10/green-party-does-not-%E2%80%9Cshy-away%E2%80%9D-from-debating-position-of-monarchy,-says-deputy-leader/)
- [2010, «Jobs and a living wage» (архив сайта партии)](https://www.greenparty.org.uk/home/archive/policies-2010/jobs-2010/)
- [2005, запуск манифеста 12.04.2005 (блог со ссылкой на BBC)](https://cambridge2000.com/azara_blog/html/2005/04/20050412_green_party.html)

История и выборы:
- [Real progress (Wikipedia)](https://en.wikipedia.org/wiki/Real_progress), [Mike Woodin (Wikipedia)](https://en.wikipedia.org/wiki/Mike_Woodin), [Margaret Wright, сайт партии](https://www.greenparty.org.uk/news.html/2012/06/28/green-party-pays-tribute-to-margaret-wright-1940-2012/)
- [Результаты всеобщих выборов (Wikipedia; числа таблицы и текста расходятся, взяты округлённо)](https://en.wikipedia.org/wiki/Green_Party_of_England_and_Wales_election_results)
- [Brighton, Pavilion, 6.5.2010](https://electionresults.parliament.uk/elections/2688), [Gorton and Denton, 26.2.2026](https://electionresults.parliament.uk/elections/4531) (реестр результатов парламента)

Только заголовки выдачи поиска (страницы не открывались): [первая зелёная администрация Brighton & Hove, 2011](https://www.brightonhovegreens.org/2011/05/12/uks-first-green-council-administration-announced/), [итоги 2011–15](https://www.greenparty.org.uk/news/2015/04/30/end-of-term-report-for-the-2011-15-brighton-and-hove-green-led-administration/), [Unite to Remain, 7.11.2019](https://www.aljazeera.com/news/2019/11/7/uk-pro-remain-parties-enter-election-pact-in-60-constituencies), [A Green New Deal, 25.07.2008](https://www.theregister.com/offbeat/2008/07/25/the-fdrs-of-green-explain-the-gentle-art-of-planet-saving/762560), [первая победа на довыборах, 2026](https://www.hellorayo.co.uk/hits-radio/uk/news/green-party-claim-first-ever-by-election-win-in-gorton-and-denton).
