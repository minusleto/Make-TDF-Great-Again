# Script performance guide

How to measure and reduce the recurring workload mdredux pays every in-game
day, week and month. Written after the first transfer pass of optimization work
from Millennium Dawn (MD), which is where every pattern below comes from.

## Bottom line

Measured with `tools/analysis/tick_audit.py` (ported from MD):

| Cadence | Before | After the energy fix | Millennium Dawn |
| --- | --- | --- | --- |
| Daily ops in global hooks | 33 227 | **24 434** | 5 674 |
| Weekly ops in global hooks | 11 843 | 11 836 | 24 977 |
| Monthly ops in global hooks | 108 494 | 108 494 | 17 970 |
| Weighted ops per country-day | 38 536 | **29 742** | 9 841 |

Weighted = daily + weekly/7 + monthly/30.

The one change behind the drop: `energy_on_daily` used to call
`ingame_update_setup` (the full economy recalculation, ~8.8k ops) every day for
every country. It now toggles a static hidden idea instead, so the recompute
happens only in the weekly pulse that MD also uses. `energy_on_daily` went from
8 816 to **28** ops; MD's is 27.

MD's `ingame_update_setup` is 8 392 ops against our 8 784, so the recompute
itself is the same weight in both mods. The win was cadence, not weight. Do not
expect a similar win from rewriting the money system.

A second change does not show up in the table at all, because the numbers above
count a scripted-trigger call as one op regardless of what is inside it. The age
objective dispatch in `MDDC_ages_scripted_triggers.txt` was a flat 42-branch
ladder walked once per objective of the current age; it is now nested by age,
which removes up to 239 branch-limit checks per country per day in a late age.
See "The auditor does not expand scripted triggers" below.

## The rule that matters most

**Never copy an MD file into mdredux.** Seventeen months of divergence means
the same filename holds different content. Transfer *patterns*, then verify the
result against our own systems. Every change must keep the same modifiers, the
same numbers, the same localisation keys and the same player-visible result. If
a change would alter balance, it is a different conversation.

## How to measure

```bash
python tools/analysis/tick_audit.py --json out.json --tree out_tree.json
python tools/analysis/tick_audit.py --list hooks --limit 0
python tools/analysis/tick_audit.py --flamegraph out.html   # interactive call tree
```

`ops` is a count of `key = ...` statements in a hook plus everything it calls
transitively. It is a **proxy for code weight, not milliseconds**. Confirm any
real gain with the in-game `profile` command on the same save, speed and
observation window.

### The auditor does not expand scripted triggers

`tick_audit.py` follows `scripted_effect` calls all the way down, but a
`scripted_trigger` used in a `limit` counts as **one** statement, whatever is
inside it. A hook that looks cheap because it delegates its real work to a
trigger can therefore be far heavier than its number suggests.

The age objective check is the worked example. The daily hook
(`common/on_actions/00_ages_on_actions.txt:18`) reported ~419 ops, but it loops
over `global.current_age_objectives` calling
`country_fulfills_current_age_objective`, which was a flat `else_if` ladder of
**42 objective branches, 499 statements, 686 lines**. Because each age owns
seven consecutive objectives (1-7, 8-14, ... 36-42), an objective in a late age
was matched only after stepping past every earlier branch:

| Age | Branch-limit checks per country per day, before | after | Reduction |
| --- | --- | --- | --- |
| 1 | 28 | 29 | ~1x (neutral) |
| 2 | 77 | 30 | 2.6x |
| 3 | 126 | 31 | 4.1x |
| 4 | 175 | 32 | 5.5x |
| 5 | 224 | 33 | 6.8x |
| 6 | 273 | 34 | 8.0x |

Two consequences worth remembering. First, when you are hunting the real cost,
grep the triggers the hot hook's `limit` blocks call, not just the effects.
Second, a ladder keyed on a range of values can be nested by the range that
owns them, which is what fixed this one.

### Reading the in-game profiler

`gamestate.hourly` dominates by a wide margin (roughly 10-15 s in a one-year
run) against `gamestate.daily` (1-2 s), `interface.tick` (0.9-1.5 s),
`gamestate.weekly` and `gamestate.monthly` (under 1.2 s each). Hourly work is
engine-side, so no on_actions or scripted_effects change will move it; the
script ceiling is the daily/weekly/monthly buckets.

The profiler writes its dump to the log as it runs, so the dump size is itself
a load. A run that produced 1.77 GB of profiler log cannot be compared against
one that produced 117 MB: the structural difference was a call tree 992 levels
deep against 24, with 7.7 M distinct nodes against 743 k, and every category
came out uniformly slower, including ones no code change touched. For a valid
A/B, delete the log before each run, keep the profiler invocation identical,
and compare `gamestate.daily` and total wall time between two runs of the same
save.

### Where the numbers lie

The auditor does not model guards, so a heavy body behind a cheap gate still
shows its full weight. These read as expensive but are not, per country per
tick:

| Site | Static | Reality |
| --- | --- | --- |
| `set_leader` (`common/scripted_effects/00_election_effects.txt:1`) | 77 302 | A 345-branch `else_if` ladder on `original_tag`. One branch runs; the rest is a summed-up artefact |
| `99_FRA_on_actions.txt:13` | 8 821 | Closed by `set_country_flag = FRA_nepad_cleanup`; fires once per campaign |
| `99_PER_on_actions.txt:92` | 82 784 | 78 572 of that is the summed `set_leader` branches; PER really pays a few thousand ops a month |
| `00_event_on_actions.txt:3` | 727 | A `random_events` weight table, cheap to roll |
| `00_ai_gui_on_actions.txt:2`, `00_terrorist_on_actions.txt:30`, `01_on_actions.txt:417` | 12 854 / 86 935 / 7 015 | Correctly closed by timed global-flag gates; amortized |

Also note `00_granpa_Misha_autopilot.txt:2` is guarded by `is_ai = no` and a
country flag, so only human players with energy automation on pay it.

## Audit procedure

Repeat after every change that touches `common/on_actions/**` or
`common/scripted_effects/**`:

1. Generate the tree and flamegraph (commands above).
2. List every global cadence hook (`scope = GLOBAL`) sorted by `total`.
3. Classify each hook's guard: timed global-flag gate / `is_ai` / one-shot
   country flag / **nothing**.
4. For each hook with no real guard, decide whether its body depends on the
   current country:
   - **No** (it only touches globals, or iterates countries itself) — wrap it in
     MD's timed global-flag gate so it runs once per period globally instead of
     once per period per country.
   - **Yes** (it applies effects to `THIS`) — a gate is **wrong**. Cheap it from
     the inside: early-out guards before heavy loops, cheapest conditions first,
     temp-variable 0/1 booleans, arrays instead of country scans, or a lower
     cadence.
5. Cross-check the static number against the table above before optimizing an
   artefact of the metric.

### The timed global-flag gate

MD's convention, and the pattern to copy for global-scope bodies:

```
if = { limit = { NOT = { has_global_flag = on_monthly_done } }
	set_global_flag = { flag = on_monthly_done value = 1 days = 27 }
	... global work ...
}
```

`days = 27` rather than 30 keeps the flag from drifting against month length.
We already do this correctly in `00_terrorist_on_actions.txt:33`,
`01_on_actions.txt:420` and `00_ai_gui_on_actions.txt:5` — leave those alone.

## Patterns worth applying

Taken from MD's `performance-patterns.md` and `simplification-patterns.md`.
Both are worth reading in full in the MD repo.

- **Hoist invariant lookups out of loops.** Cache `has_war`, `has_idea`,
  `num_of_factories` into temp variables before the loop, not inside it. A
  `CONTROLLER = { ... }` scope switch inside a state loop is the expensive case.
- **Prefer engine arrays over `every_country`.** We already maintain
  `global.EU_member`, `global.EU_potential`, `global.is_african_nation`,
  `global.AU_member`, `global.nato_members`, `global.ECOWAS_member` and
  `global.CSTO_member`. Use `for_each_scope_loop { array = ... }` instead of
  scanning every tag. `for_each_scope_loop` has no top-level `limit`; use an
  inner `if = { limit = { ... } }`.
- **Early-out guards before heavy loops.** One cheap pre-check that skips an
  entire loop saves more than any micro-optimization inside it.
- **Math expressions instead of temp chains** for a value built up and read
  once. Caveat from MD: a malformed expression evaluates to `0.0` silently and
  neither pre-commit nor CI catches it. Verify in game and read the first
  `script_math.cpp` error in `error.log`.
- **`random = { chance = N }` instead of a two-bucket `random_list` with an
  empty side.**
- **Multiply by the reciprocal instead of dividing by a constant.**
- **`tooltip =` on `for_each_scope_loop`** instead of duplicating the same body
  in both `effect_tooltip` and the loop.
- **`meta_effect` for static identifier fan-out** (decision and effect names),
  not for runtime per-index state — that is what arrays are for.
- **Do not poll dates from cadence hooks.** Historical events belong in
  `00_yearly_effects.txt` and are scheduled, not polled.

## Verified not a problem

Checked, measured, and deliberately left alone. Re-check only if the surrounding
code changes.

- **Counter-terror monthly body** (`common/on_actions/00_terrorist_on_actions.txt:30`).
  The 86 935-op body sits entirely inside one `if` gated by
  `on_monthly_terrorist_done` with `days = 28`, so it runs once per 28 days
  globally, not per country. Verified structurally: exactly two top-level blocks
  inside the effect, and the gate spans the whole 5 127 lines. It is a monthly
  spike, not per-country load.
- **The ages window** (`common/scripted_guis/eu4_like_ages_scripted_guis.txt`).
  One `scripted_gui` with `dirty = global.update_ages_gui`, refreshed by
  `update_ages_dirty`. It does not re-evaluate every frame, so the heavy
  `can_select_current_unique_age_ability` (173 statements) and
  `can_select_current_age_ability` (107) triggers are not a per-frame cost.
- **Separatism monoliths.** `GENERIC_separatism_stability_up`,
  `_protests_up`, `_police_down`, `_another_down` and
  `GENERIC_update_separatism_rebellion` in
  `common/scripted_effects/00_separatism_scripted_effects.txt` are 1 000-4 400
  lines each and are called monthly for every country at peace. They are not
  loops: each is roughly 80-370 independent top-level `if` blocks, every one
  guarded first by `owns_state = <X>` or `check_variable = { <TAG>.separatism > N }`.
  A country matching none of them pays one cheap lookup per block, about 7 800
  ops a month, or roughly 260 ops a country-day, about 1% of the daily load.
  Merging or reordering ~760 hand-written blocks of our own content to chase 1%
  is a bad trade, so it was left as is.

## Ranked work still open

Sizes are transitive ops from the current tree; the caveats column says whether
the number is real.

| Target | Ops | What to do | Caveat |
| --- | --- | --- | --- |
| `01_on_actions.txt:3` weekly global body | 11 843 | Classify each call; gate only the global ones | `ingame_update_setup` (8 784) must **stay** per-country — MD keeps it outside its gate too |
| `00_granpa_Misha_autopilot.txt:2` daily | 8 858 | Five `ingame_update_setup` calls in one daily hook; collapse to one | The calls sit between idea swaps whose conditions a recompute can change, so a single trailing call is not provably equivalent. Needs in-game check |
| `00_terrorist_on_actions.txt:30` monthly | 86 935 | Restructure our counter-terror body | Already gate-amortized to once a month, but a single 87k-op pass is a monthly hitch. Our own system; MD's refactor does not port directly |
| `00_ammo_on_actions.txt:181` monthly | 698 | Drop the redundant `count_current_consumption` | Wartime is covered by the game-rule-gated blocks at `:133`/`:157` and peacetime by `on_peace`. Saves only ~4 ops/country/day |
| `00_sanctions_on_actions.txt:11` monthly | 1 018 | Move the 11-way `has_idea` `OR` into a scripted trigger | Country-relative; a gate is wrong |
| `00_costili.txt:413` monthly | 707 | The 25-way `NOT = { has_autonomy_state = ... }` enumeration | Cannot become an array — autonomy states are static names, not runtime values. A scripted trigger removes the duplication, not the cost |
| `00_combat_state_modifiers.txt:36` monthly | 226 | Hoist the invariant `any_neighbor_state` / `CONTROLLER` work out of `every_controlled_state` | Country-relative |
| `00_event_on_actions.txt:2106`+ | 1 403 ×4 | `on_monthly_WAA/KAR/SHA/KAC` are the same body copied four times | Maintainability, not performance |
| `set_leader` ladder | 77 302 shown | MD uses a single `meta_effect` substitution over `set_leader_[TAG]` | Runtime gain is small (the ladder is cheap tag compares). The real wins are deleting 231 hand-written effects and the "forgotten tag" bug class |

## Rules

- One change per commit, so a regression can be reverted without touching the
  rest.
- Measure before and after with `tick_audit`, then confirm with in-game
  `profile` when the change is supposed to be noticeable.
- Check `error.log` after loading a save and running 30 in-game days.
- Keep behaviour-preserving cleanup in a separate commit from gameplay changes.

## Checked and rejected: bloc membership loops

Millennium Dawn's `simplification-patterns.md` documents converting
`every_country = { limit = { has_idea = NATO_member } ... }` into
`for_each_scope_loop = { array = global.nato_members ... }`, and upstream ships
`check_common_mistakes.py` to flag them. We have 174 such loops. They are not
worth changing, and two things must be checked before anyone tries again.

**They are one-shot.** Every one of them sits in a focus `completion_reward` or a
decision effect, so it runs once when the focus is taken or the decision fired,
not on a tick. Fifty-eight of them have a `limit` holding nothing but the
membership line, which makes the conversion mechanical, and even those save
roughly 0.3 seconds across a whole year of play. The other 116 need the effect
body wrapped in an inner `if`, because `for_each_scope_loop` has no top-level
`limit`, and that is a larger and riskier rewrite for the same nothing.

**Two of the arrays do not exist here.** Before converting any membership loop,
check that the array is real and maintained, because an unmaintained array makes
the loop iterate nobody and the effect silently stops happening with no line in
error.log:

| Idea | Array | `add_to_array` sites | Verdict |
| --- | --- | --- | --- |
| `EU_member` | `global.EU_member` | 16 | usable |
| `NATO_member` | `global.nato_members` | 20 | usable |
| `AU_member` | `global.AU_member` | 56 | usable |
| `CSTO_member` | `global.CSTO_member` | 9 | usable |
| `idea_gcc_member_state` | `global.gcc_member_state` | 1 | usable |
| `LoAS_member` | `global.arab_league_members` | **0** | **array absent** |
| `OAU_member` | `global.OAU_member` | 1 with 4 references | too thin to trust |

## Where the AI cost actually is

The profiler's hot surface for AI weight evaluation is 88 country loops inside
`ai_will_do` blocks, and 75 of them open with `has_opinion`. Those run on the AI
pulse for every country, so unlike the focus loops they are worth work. They
cannot be array-converted, because there is no engine array of countries that
hold an opinion; the pattern that fits is the one upstream describes as moving
work out of a repeatedly evaluated block into a periodic effect that stores the
answer, with the weight block reading the stored value.

## `is_in_array` is the largest measured gap to upstream

Counted the same way in both trees: **6 721 occurrences here against 1 273 in
Millennium Dawn**, a factor of 5.3. Two of the heaviest users are already dealt
with (the influence GUI, whose AI block is cold; and `AA_Branches.txt`, where the
loop-invariant test was hoisted out of 75 scans). The rest are untouched:

| File | Ours | Note |
| --- | --- | --- |
| `common/scripted_triggers/00_political_triggers.txt` | 1 063 | upstream's counterpart has 178 |
| `common/scripted_effects/00_subideology_scripted_effects.txt` | 866 | paired with the file below |
| `common/decisions/Coalition Decisions.txt` | 712 | |
| `common/national_focus/United States of America_Focus_Tree.txt` | 469 | |
| `common/decisions/formable_nation_decisions.txt` | 398 | |
| `common/scripted_localisation/00_subideology_scripted_localisation_alt.txt` | 276 | localisation, so it is read when text is rendered |

**The political triggers do not fit upstream's government pattern.** Their
documented rewrite is `has_government = FROM`, which compares two countries'
governments in one engine call. Our triggers are shaped differently:

```
has_conservative_government_or_in_coalition = {
    custom_trigger_tooltip = {
        tooltip = has_conservative_government_or_in_coalition_TT
        OR = {
            is_in_array = { ruling_party = 0 }        # 14 ideology ids
            ...
            is_in_array = { gov_coalition_array = 0 } # the same 14 again
            ...
        }
    }
}
```

The ideologies live in per-country arrays, so there is no engine comparison to
collapse onto; the rewrite is not available and the shape needs its own answer.
Whoever takes it next should start by deciding whether `ruling_party` and
`gov_coalition_array` need to be arrays at all, because 28 membership tests per
trigger is the cost of that choice.

## Examined and rejected, so nobody walks this ground again

Each of these looked like a target from the profiler or from a count, and each
was checked against the actual script before anything was changed.

**`99_UAR_on_action.txt:5`, monthly.** Attribution suggested 61 555 ms. The
condition is `is_neo_baathist_uar` / `is_baathist_uar`, and both are eight-line
scripted triggers wrapping four `has_country_flag` checks. There is no scan, and
the expensive GDP loops sit inside the `if`, so they only run when it passes. The
attribution was an artefact of the caller walk, not a measurement.

**`EU_POTEF_*_decision_is_valid_target`, 3.6 million calls.** These names are not
scripted triggers; `common/decisions/EU_POTEF_decisions.txt:3` defines the
decision and the engine generates a `_is_valid_target` node per candidate target.
The `target_trigger` is already ordered cheapest first, with the flag test before
the `capital_scope` continent test inside each `and`. The cost is the volume of
validations, not a redundant construct.

**`on_daily` hooks, 108 052 ms over 82 162 calls.**
`00_ai_gui_on_actions.txt:2` holds 1 562 lines, but it is guarded by the global
`week_checked` flag with `days = 1`, so only the first country each day proceeds
and the heavy block runs once a week. The expensive `any_other_country` sits
behind a cheap `has_idea` test. This hook is written correctly.

**`on_weekly` hooks, 107 650 ms against upstream's 38 573.** There are only four,
and the big one at `01_on_actions.txt:3` calls `clear_spy_sat_mission_arrays`,
`update_SPY_mission_num`, `update_sat_systems_stats` and
`worker_requirements_variable_gdpc_converging`, all of which operate on the
calling country's own arrays and variables. Per-country is the right cadence for
them, so there is no redundancy to remove.

**`missile_ui_update`, 11 700 calls a year.** It does bump a global dirty counter
from a per-country weekly hook, which is the anti-pattern upstream warns about.
But the GUI it dirties costs 47 ms across a whole year, so there is nothing to
recover.

## What is actually left

Nothing on the script side that is both mechanical and measurable. The remaining
gap to upstream is engine time: `ai_update` at 907 529 ms is 38% of a run, and
`CAIPoliticalMinister` costs 0.62 ms per call against upstream's 0.33 with the
same call count. Two attempts to move that by simplifying the script it reads
moved their own labels and left it flat, so it is not driven by trigger cost.

The one lever still unexploited is the data model behind
`00_political_triggers.txt`, where 28 `is_in_array` membership tests per trigger
stand in for what upstream expresses as a single `has_government` comparison.
That is a design change, not a port.

## Located: the source of `any_other_country`

`any_other_country` costs 144 926 ms a year with about 3.5 million entries and had
no owner until now. It is
[00_terrorist_on_actions.txt:3085](mdredux/common/on_actions/00_terrorist_on_actions.txt#L3085),
a single `every_country` block of 169 lines holding **eight** nested
`any_other_country` scans at lines 3090, 3110, 3118, 3153, 3169, 3186, 3200 and
3214. That is quadratic: roughly 225 outer countries times eight scans times 225
inner countries, about 405 000 country visits per pass, and the whole terrorist
hook runs about thirteen times a year because it is guarded by a global flag with
`days = 28`. Five million visits, which is the figure the profiler shows.

The guard itself is correct and the block is not sloppy. The problem is the shape:
eight separate sweeps of the country list from inside a loop over the country
list. Collapsing them is not mechanical, because the eight scans are interleaved
with effects and test different things, so it needs someone to read the 169 lines
and decide which of the eight are conditions and which set state.

Two cheaper routes exist and both need the same reading:

- Give the outer `every_country` a cheap `limit` so most countries skip the eight
  sweeps entirely. Upstream calls this an early-out guard, and it is additive
  rather than a rewrite, but the limit has to be derived from what the block
  actually tests or it silently changes behaviour.
- Merge the eight scans into one sweep that sets flags, then act on the flags.
  That is the rewrite.

### Read in full, and both suggested routes are dead

The block was read line by line. It holds eight `if` blocks, and the cost is six
`any_other_country` sweeps, one per question, each asking whether some other
country satisfies a condition and then adding a fixed amount to `terrorism_mana`
and `terrorism_hate`.

**The early-out route does not apply.** Only the first three `if` blocks carry the
shared `no_jihadist_government = yes` test; blocks four, five and six have no such
guard. Wrapping all eight would newly gate three of them and change behaviour.
Wrapping just the three that share it saves about 5 850 evaluations of that
scripted trigger a year, which is nothing.

**The merge route is not safe.** The six sweeps add different amounts, 12, 8, 10,
2, 6 and 6, and each `any_other_country` means "exists a country such that", so
the amount is added **once** per pass. Folding them into a single sweep with
per-country effects would add the amount once per matching country instead. The
`clamp_variable = { max = 100 }` that follows each one might hide the difference,
but that is not something to assume.

So this block has no mechanical rewrite. The only sound fix is the one upstream
uses elsewhere: maintain the answers, such as a flag saying an islamist or fascist
power is at war with this country, and let the cycle read the flag. That is a
redesign of this subsystem, not a transformation of it, and it needs someone who
knows what the terrorism system is supposed to do.

## What is left, and exactly what decision unblocks each

The mechanical work in this mod is done. Everything that could be found by
counting, by profiling, or by reading upstream and transforming accordingly has
been applied, and the remaining levers are redesigns. Each one is written here with
the decision it needs, so nobody has to rediscover it.

**The economy recalculation, 338 032 ms, fourteen per cent of a run.**
`ingame_update_setup` recomputes a country's entire economy and is called 63 464
times a year, mostly from idea `on_add` and `on_remove` effects, so it fires on
every law change. The safe subset is already done: the AI no longer recalculates
instantly where the call is the last statement of its block, which was
twenty-three places. The remaining seventy-six have code after the call, and
whether that code reads the recalculated values has to be judged one block at a
time. The full fix is a dirty flag plus one recalculation per pulse, which removes
almost all sixty-three thousand calls but changes when the numbers a player sees
update.

**The terrorist cycle, 144 926 ms, six per cent.** One `every_country` block of
169 lines at `00_terrorist_on_actions.txt:3085` holding six `any_other_country`
sweeps, so the work is quadratic and runs about thirteen times a year. It cannot
be merged or reordered, and the reason is in the file: the six blocks add
different amounts to `terrorism_mana` and each is followed by a clamp at 100, so
order and grouping both matter. The sound fix is to maintain the six answers as
flags and let the cycle read them.

**The political triggers, 4 834 reads of `ruling_party`.** A member test of a
constant against a per-country array, standing in for what upstream expresses as a
single `has_government` comparison. It cannot be ported: `ruling_party` holds
numeric sub-ideology ids written in 576 places, while `has_government` here only
ever takes the five vanilla ideology names. Replacing the reads means replacing
the storage, which is a change to the political system rather than to its
performance.

## A guard that was checked and rejected

The ideology test repeated in three of the terrorist sweeps lists ten Nigerian
ideas, `NIG_islamic_majority_1_idea` through `_10_idea`, which are then tested
against every country in the world. Gating them behind the tag looked like an easy
win and is not safe: the ideas themselves declare `allowed = { tag = NIG }`, but
`events/Libya.txt:353` grants one of them to Libya. So either that event does
nothing, or `add_ideas` does not honour `allowed`, and a tag guard would silently
stop terrorism for whichever country actually holds the idea. Ten saved checks out
of seventeen, in three sweeps of six, is not worth that.

## Regional triggers and regional arrays: checked, not worth converting

There are 103 places where a country sweep filters on a regional trigger, 75 of
them on `is_african_nation`. The matching arrays exist and are trustworthy: the
startup block that builds them says in its own comment that they mirror the
triggers, they are written once for 86 tags, and nothing ever clears them or
removes from them, so African membership cannot drift.

It is still not worth doing. Grouping the sites by the block that encloses them
gives 69 in effect context against **one** in trigger context. Those 69 are focus
completion rewards, which run once when a focus is taken, so converting them
changes a cost that is already paid once. Same conclusion as the bloc membership
loops, and the same lesson: count where a construct sits before counting how many
times it appears.

`is_european_nation` is the case worth recording for a different reason. Upstream
carries the identical trigger, 93 lines of `original_tag` comparisons against our
95, so there is nothing to port and its 4.6 ms per evaluation is inherited rather
than introduced. What upstream does differently is keep a regional array
**alongside** the trigger and use the array wherever it needs to iterate European
nations. That is the pattern to copy if a hot iterate site ever appears: keep the
per-country question as a trigger, and answer the iterate question from an array.

## The foreign minister, and why its biggest counters are not defects

`CAIForeignMinister` is 1 660.8 s of CPU against a 2 471.5 s run, and it does not
appear in the top-level self table at all, which is why it went unexamined for so
long. Its largest inner counters, with the per-call cost they work out to:

| label | total | entries | per call |
| --- | --- | --- | --- |
| `is_in_array` | 94 377 ms self | 78 M | 1.2 us |
| `has_war_with` | 48 843 ms self | 163 M | 0.3 us |
| `has_volunteers_amount_from` | 34 142 ms self | **284 M** | **0.12 us** |
| `custom_trigger_tooltip` | 94 537 ms total | 56 M | - |
| `share_satellites_with_friends` | 88 605 ms total | 3.5 M | - |

The 284 million figure looks like a defect and is not one. Asked through
`who_calls.py`, those calls come from 502 `any_other_country` and 215 `any_country`
sweeps, and the trigger costs 0.12 us each, less than a `has_idea` at 0.46 us. The
engine is simply being asked one question per country per sweep, and that question
is the query. Moving it later in the sweep would only help if the conditions that
would run instead were more selective, and nothing in the dump says which they are,
so a cheap-first rule is the wrong tool here.

Two things in that branch were real and are fixed: `share_satellites_with_friends`
asked two volunteer questions before the cheap club tests, and it asked opinion
thresholds before the club tests as well. Both are reorderings, both verified as
pure moves.

The four `DIPLOMACY_*_ENABLE_TRIGGER` triggers, about 48 s between them, are
game-rule chains of `if` and `else_if` over mutually exclusive global flags. Their
own self time is 1.8 to 2.5 s each, the rest is what runs inside, and a chain of
`else_if` over flags is semantics rather than redundancy, so there is nothing to
reorder.

## The largest script lever left is the political data model, now measured

`is_in_array` costs **180.1 s of CPU** across 96 278 occurrences, and asking
`who_calls.py` where it comes from puts almost all of it on one design decision:

| caller | ms | note |
| --- | --- | --- |
| `CAIForeignMinister` | 81 980 | 71 M evaluations directly under the minister |
| `scripted_gui_ai` | 35 682 | |
| `jihadist_government` | 17 666 | reads `ruling_party` and `gov_coalition_array` |
| `for_each_loop` | 11 756 | |
| `has_autocratic_government` | 3 817 | 13 of its 13 tests are `ruling_party` |
| `emerging_communist_state_are_in_power` and the rest of the `*_are_in_power` family | ~6 000 | each is one `ruling_party` test |

Every one of those scripted triggers is an `is_in_array` membership test of a
constant against a per-country array, and `is_in_array` is the most expensive
primitive per call in this branch at 1.2 us against 0.18 to 0.46 for the engine's
own comparisons. Upstream answers the same question with a single
`has_government` comparison, which is not available here: `ruling_party` holds
numeric sub-ideology ids written in 576 places, while `has_government` in this mod
only ever takes the five vanilla names.

So this is the decision, not a task: replacing the reads means replacing the
storage, which changes the political system rather than its performance. It is the
single biggest script-side number left, and it is why the mechanical work is done.

## Two more candidate fixes, both rejected on the arithmetic

**Caching the `defence_08` and `defence_09` strength scan.** Those two `available`
blocks each hold `any_country = { is_justifying_wargoal_against = ROOT
strength_ratio = { tag = ROOT ratio > 2.0 } }`, the most expensive single condition
found anywhere in the mod at 14.6 ms per evaluation. Moving it behind a country
variable refreshed on a pulse looks obvious until the counts are compared: the two
blocks are evaluated **454 times in a whole run**, which is 6.6 s and 6.1 s, while a
monthly pulse over about 200 countries would run the same scan 2 400 times a year
and a yearly one would still run it 200 times for a saving of a couple of seconds,
against the cost of the numbers going stale. The scan is expensive per evaluation
but it is not evaluated often, and that is the whole answer.

**Stripping `custom_trigger_tooltip` from AI-only paths.** The foreign minister
shows 94 537 ms under that wrapper with 15 349 ms of it self time, and an AI has no
tooltip to render. But a sweep of the mod finds **zero** wrappers inside `ai_will_do`,
`ai_check` or `ai_enabled`: the 3 383 in the mod are all in decisions, ideas and
focus conditions, which a player also reads, so the wrapper is doing its job for
them. Removing it would trade a visible tooltip for seconds.

## Upstream's profile against ours, label by label

Both dumps are one-year runs on the same machine. Wall time is 1 889 533 ms for
upstream and 2 471 545 ms here, so the mod is about 31 per cent slower overall. The
gap is not spread evenly, and this table is the ranked list of where it comes from.

| label | upstream | ours | ratio |
| --- | --- | --- | --- |
| `ingame_update_setup` | 67 179 ms, 502 nodes | **306 900 ms**, 1 030 occurrences | **4.6x** |
| `scripted_gui_ai` | 41 586 ms | 237 816 ms | 5.7x |
| `has_idea` | 31 824 ms | 86 343 ms | 2.7x |
| `CAIPoliticalMinister` | 2 199 314 ms | 3 651 344 ms | 1.66x |
| `check_variable` | 92 915 ms | 138 757 ms | 1.5x |
| `is_in_array` | 129 527 ms | 180 100 ms | 1.4x |
| `country.calc_modifier` | 24 795 ms | 32 298 ms | 1.3x |
| `CAIForeignMinister` | 1 542 468 ms | 1 660 808 ms | 1.08x |

Node counts are not comparable between dumps, because the same label can be counted
as one node or as many depending on how the engine names the enclosing block. The
totals are the honest comparison.

**The economy recalculation is the largest divergence in the whole comparison**, at
4.6 times upstream's cost. Checked and ruled out: it is not recursive. All eighteen
sub-effects it calls were examined and none calls it back. Its cost splits as
153 468 ms of its own work and children, 71 186 ms reached through
`update_operation_ai` on the weekly hook at `05_lar_on_actions.txt:1070`, which is
guarded by `is_ai` and an intelligence agency, and 49 758 ms through the energy
daily at `00_on_actions.txt:117`. Upstream spends a sixth of that.

## The operation AI lead: checked, and it is not ours

The economy recalculation's cost was traced to three sources, and the largest of the
non-obvious ones looked like a weekly hook: 71 186 ms reached through
`common/on_actions/05_lar_on_actions.txt:1070`. That block does one thing, call
`update_operation_ai`, so the question was whether the operation AI pulls the economy
recalculation with it.

It does not. `update_operation_ai` is 223 lines here and 221 upstream, the two are
the same effect with the same heavy constructs inside, one `get_highest_scored_country`
and one `every_operative`, and **neither version contains a single reference to
`ingame_update_setup`**. What it calls under `get_highest_scored_country` is the scorer
`ai_generic_operation_target_scorer`, which is defined in neither mod, so it is a
vanilla scorer and no script of ours runs inside it.

So this is an attribution that does not point at a defect, and the honest reading is
that the economy recalculation's total is what it is, 4.6 times upstream's, spread over
its own work and every place that asks for it rather than concentrated in one bad call
site.

One real difference did turn up. Both mods call `update_operation_ai` from `on_weekly`,
but this mod also requires `is_ai = yes` where upstream only requires an intelligence
agency, so this mod runs it for fewer countries, not more.

## The scripted GUI AI pass, and the one panel that dominates it

`scripted_gui_ai` is 351.6 s of CPU, 14.2 per cent of the run, against upstream's
41 586 ms. The counts say the difference is not volume of work: upstream carries
**more** AI-enabled panels than this mod, 45 `ai_enabled` blocks against 22 and 20
`ai_weights` blocks against 13, and both mods have 52 or 53 `scripted_gui` blocks.
Cadence was already matched, with `ai_test_interval` at 96 to 2880 here against 96 to
480 there and the weight cap at one per pass.

The difference is size, and it is concentrated in a single file:

| | ours | upstream |
| --- | --- | --- |
| total lines under `common/scripted_guis` | 42 042 | 32 790 |
| largest panel | `influence_scripted_gui.txt`, **13 306 lines** | `00_missiles_scripted_guis.txt`, 9 684 |
| largest non-missile panel | the influence panel above | 3 597 |
| energy panel | 1 535 | 665 |
| money panel | 3 083 | 1 269 |

A third of this mod's entire GUI script is the influence panel, and upstream has
nothing of that shape or size. Inside `scripted_gui_ai` its triggers are the largest
script-side items by a wide margin, and they are large per node rather than numerous:

| label | total | self | nodes |
| --- | --- | --- | --- |
| `is_influencer` | 17 407 ms | 397 ms | **14** |
| `influence_higher_10` | 12 422 ms | 289 ms | **4** |
| `is_top3_thirty_influencer` | 3 796 ms | - | 2 |

Fourteen evaluations costing seventeen seconds, and four costing twelve, is not a
population problem like the political triggers. It is a handful of very expensive
scripted triggers, each evaluating a large `is_in_array` over the influence arrays,
and `is_in_array` inside this pass is 35 824 ms of self time over 224 nodes.

That is the next target and it is a real one: the panel is the only place in the mod
where a handful of trigger evaluations carry tens of seconds, and upstream offers no
counterpart to compare against because it does not build a panel this way.

### Correction: it is the number of buttons, not expensive triggers

The entry above called this a handful of expensive evaluations rather than a
population. Reading the triggers shows that is wrong and the arithmetic says so.
`is_influencer` is thirteen lines, an OR of seven `check_variable` tests, and its own
self time is 397 ms; its 17 407 ms is the sum of about 283 000 cheap evaluations of
those seven tests. `influence_higher_10` is the same story, thirty-four lines whose
12 422 ms is the sum of its calls.

The cause is one block. The influence panel's `ai_weights` at
`influence_scripted_gui.txt:804` is **12 446 lines with roughly 3 511 weighted buttons
in a single block**, against an `ai_enabled` of `always = yes`. At the panel's 720-hour
interval that is twelve AI passes a year over about two hundred countries, each
weighing every one of those buttons. Nothing about the individual trigger is wrong;
there are simply three and a half thousand of them.

Upstream has no panel of this shape, so there is nothing to port. The question this
raises is a design one, and it is the same question upstream answers with
`meta_effect`: when N entries differ only by an index, that is one block and a loop,
not N blocks. Three and a half thousand weighted entries in one panel is what an
influence system looks like when every possible (country, influencer) pair is written
out by hand.

### Second correction: nine buttons with enormous weight lists, not thousands of buttons

The correction above was itself wrong about the shape, so both statements are
replaced by what the block actually contains. `ai_weights` at
`influence_scripted_gui.txt:804` has **nine direct children**, not three and a half
thousand: the earlier figure counted every nested `modifier` block as if it were a
button. The truth is worse in one way and better in another.

| button | size of its `ai_will_do` |
| --- | --- |
| `opt_influence_action_button_click` | 72 547 characters |
| `opt_aid_button_click` | 51 230 |
| `opt_influence_action_button_right_click` | 50 922 |
| median of the nine | 2 474 |

Nine buttons, each with a weight list of hundreds of `modifier` blocks, is what
`is_influencer`'s 283 000 evaluations come from: the trigger sits inside those lists
and is re-asked for every target on every AI pass.

**Reordering those modifiers is not available.** Inside one `modifier`, the wiki is
explicit that `add` and `factor` may sit anywhere with almost no difference, and it
notes that a matching `factor = 0` causes an early end of the evaluation. Across
modifiers the order does matter, because `add` and `factor` do not commute: an
`add = 5` before a `factor = 0` followed by an `add = 3` gives 3, while moving the
`factor = 0` to the front gives 8. So the only safe rewrite is the one upstream
answers with `meta_effect`, and it applies to the nine weight lists rather than to
three thousand buttons.

Counted per button, the weight lists are almost entirely additive scoring rather than
rejection:

| button | modifiers | `factor = 0` | `add` |
| --- | --- | --- | --- |
| `opt_influence_action_button_click` | 329 | 9 | 310 |
| `opt_influence_action_button_right_click` | 327 | 8 | 309 |
| `opt_target_other_button_click` | 326 | 7 | 309 |
| `opt_aid_button_click` | 325 | 6 | 309 |
| the remaining five | 1 to 8 | 0 to 4 | 1 to 7 |

That is the mechanism behind the cost. Six to nine rejections in a list of three
hundred modifiers means almost nothing stops the evaluation early, so the engine
walks all nine hundred add-scoring modifiers per button for every target on every AI
pass. `is_influencer` and the other triggers are simply inside that walk.

The one fix worth trying is an early rejection: the wiki states that a matching
`factor = 0` causes an early end of the evaluation, so a rejection placed first would
skip the rest. That argument only holds if the engine really does stop there, and it
is the one claim in this note that has not been confirmed by a run, so it should be
tested on a single button before being applied to all nine.

## The influence weight lists are an outlier against both trees

A census of every `ai_will_do` block settles whether the influence panel is merely
large or genuinely unlike anything else:

| | ours | upstream |
| --- | --- | --- |
| `ai_will_do` blocks | 33 056 | 48 127 |
| `modifier` blocks inside them | 11 873 | **56 474** |
| mean modifiers per block | 0.4 | 1.2 |
| blocks holding 40 or more modifiers | **5** | **0** |

Upstream writes almost five times as many weight modifiers as this mod does and never
puts more than forty in one block. Here the mean is under one, and the five exceptions
are the four influence buttons at 329, 327, 326 and 325 modifiers plus one EU panel at
43. So the panel is not a bigger version of a normal pattern; it is a different shape,
and it is the only one of its kind in either tree.

That also rules out the mechanical options. A list of 325 modifiers cannot be
reordered for an early exit without relying on the unconfirmed `factor = 0` behaviour,
the modifiers cannot be merged because each encodes a different target's score, and
`meta_effect` needs entries that differ by an index rather than by a country. What is
left is writing the scoring as one computed value per target instead of three hundred
branches, which is a design change to the influence system.

## A near miss worth recording: a scan bug that looked like dead weight

Searching the four large influence weight lists for conditions that can never fire
turned up two idea names, `paralyzing_corruption` and `negligible_corruption`,
referenced nine times in those lists and defined nowhere according to the same scan.
Five modifiers whose only conditions were those references looked like dead weight,
and deleting dead weight from a 325-modifier list is free.

They are not dead. Both ideas are defined, at `common/ideas/AA_corruption_laws.txt:6`
and `:602`, and are referenced 233 times across the mod. The extraction pattern
allowed up to three leading spaces for a definition and those two sit deeper, so the
scan could not see them. Deleting those five modifiers would have removed live scoring
branches from four of the heaviest weight lists in the mod, changing AI behaviour
while looking like cleanup.

The lesson is narrow and worth keeping: when a scan decides what exists by matching
indentation, check the pattern against a definition known to exist before trusting a
"not found" answer. Every other negative result in this page came from a measurement;
this one came from a regex, and it was wrong.
