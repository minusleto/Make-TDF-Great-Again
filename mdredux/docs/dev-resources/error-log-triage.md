# error.log triage

How to read `error.log`, what was in it after a one-year test run, and what is
still open. The log lives in the user directory (`Hearts of Iron IV/logs/`),
written every session; a one-year unpaused run on the current main produced
**1 919 lines**.

## Census from the one-year run

| Count | Source | Class |
| --- | --- | --- |
| 1 331 | `trigger.cpp` / `effect.cpp` | `Invalid Scope` |
| 363 | `gameidler.cpp` | `AI tried to post an invalid command: unlock_trait_command` |
| 99 | `session.cpp` | `Dropped command: ...` |
| 49 | `gameidler.cpp` | `AI tried to post an invalid command: order_assign_command` |
| 17 | `state_effect_implementation.cpp` | `Failed to find building for damage effect` |
| 7 | `orderscommands.cpp` | `Failed to create orders group` |
| 7 | `graphics.cpp` | `No font with name` |
| 3 | `production_effect_implementation.cpp` | `add_offsite_building` level mismatch |
| ~12 | mod data | one-off script and data errors, listed below |

### Invalid Scope, broken down

| Count | File | Call | Scope given |
| --- | --- | --- | --- |
| 1 230 | `common/scripted_effects/00_investment_scripted_effects.txt` | `has_idea` | State |
| 84 | `common/scripted_localisation/99_SOV_scripted_localisation.txt` | `has_idea` | None |
| 12 | `common/scripted_guis/01_investment_scripted_gui.txt` | `set_country_flag` | State |
| 5 | `common/special_projects/projects/civilian_projects.txt` | `has_idea` | Special project |

`Invalid Scope` is the highest-value class to chase: it is deterministic, it
names the exact `file:line` and both scopes, and an errored trigger evaluates
false, so these are silent gameplay bugs rather than just noise.

## Fixed

Committed on `feature/optimization-transfer`:

- **1 230 + 12** in the investment code. Fifteen identical blocks in
  `add_finished_buildings` tested `has_idea` while the scope is the project's
  state; the event text says local officials **of the host country** embezzled
  the funds, so the checks now run in `CONTROLLER` scope. The 90 checks and all
  90 (idea, value) pairs are unchanged. `core_state_click` set a country flag in
  `selected_state_context`, so the flag was never set and
  `core_state_click_enabled`, which reads it, never saw an integration running;
  wrapped in `ROOT`.
- **4** in `common/national_focus/00_VisegradGroup_shared.txt`. `VG_defense_treaty`
  used `every_country` while handing out guarantees, and the focus owner carries
  `Visegrad_group` too, so it guaranteed itself. The sibling focus already used
  `every_other_country`.
- **1** in `common/technologies/infantry.txt`. `infantry_weapons` listed
  `Special_Forces` under `enable_subunits`, but that battalion is `active = yes`
  from the start while every other entry is `active = no`, so there was nothing
  to enable.
- **1** in `common/national_focus/Hezbollah_Focus_Tree.txt`.
  `HEZ_Preparing_Iranian_businesses` puppeted HEZ unconditionally, which errors
  when HEZ is already a subject.
- **84** in `common/scripted_localisation/99_SOV_scripted_localisation.txt`.
  **Reopened: the first attempt was wrong.** Wrapping the triggers in `ROOT`
  moved the error rather than removing it. The next run reported
  `root: Invalid Scope ... provided: None`, which says the evaluation context
  has no scope at all, so `ROOT` is `None` as well. There is nothing inside a
  `defined_text` trigger that can repair this. See "Scripted localisation has no
  scope to read" below.

Expected effect on the next one-year run, measured: **1 919 -> 657 lines, 66% of
the log gone.**

## Open, and why

Two of these need a gameplay decision rather than a mechanical fix.

### Scripted localisation has no scope to read (42 lines, plus 28 in special projects)

`common/scripted_localisation/99_SOV_scripted_localisation.txt` is not the
problem. Millennium Dawn's `99_SOV_scripted_localisation.txt` uses the same bare
`has_idea` in 44 triggers and logs **zero** of these errors. What differs is who
calls the keys:

| Caller | Scope at evaluation |
| --- | --- |
| `common/ideas/Russian_ideas.txt:4266`, `custom_modifier_tooltip` | none |
| `interface/MD_SUB_subjects_guis.gui:130,148`, `pdx_tooltip` | none |

Both render the text with `provided: None`, so every country trigger inside falls
back to false and the branch text is not selected. All 42 lines carry the same
timestamp, `2000.01.01.12`, so this is a single pass at load rather than a cost
that recurs during play.

The same trap catches `common/special_projects/projects/*.txt`. There the scope
is the special project: `has_idea` reports `provided: Special Project`, and those
errors do recur during play, at dates like `2000.08.10` and `2000.11.20`. Neither
`ROOT` nor `FROM` reaches the country from a special project, so an earlier
attempt that swapped one for the other changed nothing and was reverted.

Neither can be fixed from inside the loc. The options are to move the text to a
caller that has a scope, or to have the trigger read only global state, for
example a global flag mirrored wherever the branch ideas are granted in
`common/national_focus/Russia_Focus_Tree.txt`. The second is a wide change with a
stale-text risk if a grant site is missed, so it needs a decision. Before making
it, confirm in game whether the tooltip is already correct for a country that has
the ideas: if it is, this is load-time noise and mirroring would trade correct
text for silence.

### `sub_unit_bonus` is not a valid doctrine key (1 line)

`common/doctrines/subdoctrines/land/land_equipment.txt:967`:

```
	sub_unit_bonus = {
		armor_Bat = {
			build_cost_ic = 0.1
			armor_value = 0.15
			...
			instant = yes
		}
	}
```

The engine rejects the key, so **these bonuses never applied**. Millennium Dawn
never uses `sub_unit_bonus` anywhere; upstream grants equipment bonuses through
`rewards = { <reward> = { <category> = { ... } } }` and uses `sub_units = { ... }`
only as a mastery filter. Turning these numbers on changes doctrine strength, so
it is left for a decision.

### `create_unit` into an enemy province (1 line)

`events/Libya.txt:3287`, in `LibyaFocus.76`. The event releases DAR, has DAR
declare war on SUD, and then spawns DAR units in `capital_scope`, which after the
declaration is an enemy province for DAR. Either the units belong somewhere else
(DAR's own capital) or the event should not declare war first; both change what
the player sees.

### Engine and AI commands (363 + 99 + 49 + 17 + 7 + 7)

`unlock_trait_command`, `order_assign_command`, `Dropped command`,
`Failed to find building for damage effect`, `Failed to create orders group` and
`No font with name` are reported by engine/AI source files. They may be caused by
mod data, but nothing in the message names a mod file, so they need a different
approach: reproduce one instance, then bisect.

**`unlock_trait_command` is the AI's MIO trait unlock, and it is engine
behaviour rather than a data bug.** The command is
`NIndustrialOrganisation::CUnlockIndustrialOrganisationTrait`, identified from
the literal string table of `hoi4.exe`, where the whole trait surface of that
namespace is `complete_mio_trait`, `unlock_mio_trait_tooltip`,
`add_mio_trait_to_queue`, `has_mio_trait` and `has_mio_size`. Unit leader and
country leader traits use differently named paths (`CLearnTraitCommand`,
`add_country_leader_trait`) and cannot produce this line.

The engine rejects the command when the trait cannot be unlocked at that moment,
and its own assert strings name the reasons: the trait is not in the MIO, it is
already unlocked, `_TraitPoints > 0` fails, the queue does not match, or the
tree rules (`available`/`visible`/parents/`mutually_exclusive`) forbid it. Trait
points come only from MIO size-ups, `FUNDS_FOR_SIZE_UP` 700 in
`common/defines/00_defines.lua` and `UNLOCKED_TRAITS_PER_SIZE_UP` 1. At the first
AI tick no MIO has funded a size-up, so every proposed unlock fails. That
explains both the first-tick spike and the decaying tail: the AI retries as funds
accumulate.

Three things were checked and found not to be the cause:

- **The MIO data is clean.** Across 410 MIOs and 2 618 trait blocks there are no
  duplicate tokens, no missing parents, no unreachable traits, no asymmetric or
  self-conflicting `mutually_exclusive`, and no `initial_trait` collisions. The
  count tracks the number of MIO definitions, not traits: MD has 3.8x our trait
  blocks and the same burst, and errors per MIO definition is 0.63 in both.
- **The starting size is not a bug either.** `calculate_starting_mio_size`
  (`common/scripted_effects/00_startup_effects.txt:6753`) does give most countries
  `tmp_lvl = 0`, since only the four power tiers and NATO add levels. But the
  tiers are assigned by `set_power_ranking_ideas_for_every_country` at
  `common/on_actions/00_on_actions.txt:3054`, and the MIO size is calculated later
  at `:3079`, so the ordering is correct and `tmp_lvl` reflects the intended tier.
  Countries below regional power are meant to start at size 0.
- **The 14 `available = { has_mio_size > 5 }` blocks are policies, not traits**
  (`common/military_industrial_organization/policies/`), attached with
  `attach_policy_command`, and cannot produce this line.

**The vanilla test says the cause is ours.** A run with no mods, 25 in-game days,
100 MIO definitions, produced **zero** `unlock_trait_command` lines in
`error.log` (23 lines total, all unrelated). So the engine does not emit this on
its own, and the "engine noise" reading above is wrong. Vanilla never posts the
command because no MIO has a trait point on the first tick, so the AI has
nothing to propose. We do grant points at start, which is what makes the AI try.

Four candidate causes were then tested against the data and rejected:

- **Broken MIO data.** No duplicate tokens, no missing parents, no unreachable
  traits, no bad exclusions across 410 MIOs and 2 618 trait blocks.
- **Starting-size ordering.** `set_power_ranking_ideas_for_every_country` runs at
  `common/on_actions/00_on_actions.txt:3054` and `calculate_starting_mio_size` at
  `:3079`, so the tier is already assigned when the size is computed. Countries
  below regional power are meant to start at zero.
- **`initial_trait` colliding with a trait the AI can unlock.** Across all 216
  MIO blocks that carry an `initial_trait`, none of the 118 distinct initial
  trait names also appears as a `token` in the same MIO's tree. Zero collisions,
  so nothing is "already unlocked" in the sense the AI would trip over.
- **`free_trait_picks` double-counting trait points.** All 4 918 uses are money:
  `on_complete` spends one and otherwise calls `small_expenditure`, for example
  `MD_SWE_organizations.txt:104`. It is not a point and cannot desync the count.

What survives, and the experiment that separates the two:

- **Points.** The AI may propose more unlocks in one tick than the MIO has
  points for, now that we hand out starting size (`add_mio_size` 62 times,
  `add_mio_funds` 55 times).
- **Tree rules.** 83 trait-level `available` blocks are gated on techs, focuses,
  dates or DLC, while `ai_will_do` sits on essentially every trait in this mod
  (2 660 blocks against vanilla's 202 of 542) and
  `INDUSTRIAL_ORG_TRAIT_UNLOCK_RANDOMNESS = 3` picks randomly among the top 3. If
  a gated trait ranks, the AI can pick something it cannot take.

In a throwaway copy, set those 83 `available` blocks to `always = yes` and run
three days. If the count collapses, gated-but-desired traits are the cause, and
the mechanics-preserving fix is `ai_will_do = { base = 0 }` on the gated traits:
they stay unlockable by the player and by script, only the AI stops ranking them.
If the count holds, the gate is points and the fix belongs in the starting grant.


## How to re-measure

Run the same one-year unpaused test and compare the log against this census.
Group by message with the leading timestamp and line numbers stripped, then look
at what is new rather than the raw total, because the total moves with how many
random events fired. The profiler run that goes with it should keep
`ai_test_interval`-style differences out: delete the log before each run and keep
the invocation identical. Note that a profiler dump written by only one thread
(`num_threads` 1 instead of 26+) captures a fraction of the work and is not
comparable to a full run.

## Compared against upstream's log: what to ignore and what is ours

Upstream's own `error.log` is the control here, and it settles most of the list.
Counts are lines matching each message in their log against ours from the same
kind of one-year run.

| message | upstream | ours | reading |
| --- | --- | --- | --- |
| `Dropped command` | 703 | 119 | engine noise, we have six times fewer |
| `AI tried to post an invalid command` | 360 | 57 | engine noise |
| `on_ruling_party_change`, a dropped command type | 62 | 60 | theirs too, not our `07_nsb_on_actions.txt` |
| `Failed to create orders group` | 1 | 7 | ours, and rare |
| `add_equipment_to_stockpile`, archetype without equipment | 1 | 1 | both |
| **`Failed to find building for damage effect`** | **0** | **16** | ours |
| **`add_offsite_building`, subtracting levels a building lacks** | **0** | **7** | ours |
| **`No font with name`** | **0** | **7** | ours, interface |
| **`diplomatic_relation`, relation already exists** | **0** | **3** | ours |

So of 383 lines, about 176 are the engine's own command queue and are not a defect
in this mod at all; upstream drops more than six times as many. The roughly 33 lines
that upstream never logs are the real ones: a script damages a building that is not
in the state, removes levels a building does not have, names a font that is absent,
or sets a guarantee that already exists. The first two are engine-side messages that
do not name a mod file, so they have to be found by searching the scripted effects
that damage and remove buildings rather than by reading the log.
