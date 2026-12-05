# Reading a profiler.log

The in-game `profile` console command writes `profiler.log` next to the other
logs. It is the only measurement of where the game actually spends time, as
opposed to `tick_audit.py`, which counts script statements as a proxy.

## Tools

- **Community web visualiser**:
  [HOI4 Profiler Data Visualizer](https://economic-crisis.github.io/WebTools/profiler_visualizer/profiler_visualizer.html).
  Drag `profiler.log` onto the page. It reads the file with `FileReader` and
  `JSON.parse`, so the whole dump has to fit in browser memory. Our dumps are
  **1.8 GB** and will not open; use it for short profiling sessions.
- **This repo**: `tools/analysis/profiler_decode.py`. Streaming, line oriented,
  constant memory. It aggregates by label and prints the two tables that answer
  "what is eating the time", and can write folded stacks for
  [speedscope.app](https://www.speedscope.app/) or `flamegraph.pl`.

```bash
python tools/analysis/profiler_decode.py profiler.log --top 30
python tools/analysis/profiler_decode.py profiler.log --json out.json
python tools/analysis/profiler_decode.py profiler.log --folded out.folded --min-ms 5
```

## The format, and its four traps

The dump is a pretty-printed tree, four spaces per level. A node is

```
"7792205_common/on_actions/00_event_on_actions.txt:2137" : {
    "duration" : 2022,
    "entry" : 12,
    "profiled" : 11,
    ...
}
```

1. **The numeric prefix is unique per node.** The same script location appears
   under a new id every single time it is profiled, so a 1.8 GB dump has
   millions of "distinct" nodes and aggregating on the raw key gives nothing.
   Strip the leading `<digits>_` first; that collapses ~7.7 M nodes to ~25 k
   labels.
2. **`duration` is in 100 ns ticks, not nanoseconds.** The header's
   `duration_in_ms` is exactly `duration / 1e7`, so ms = ticks / 1e4. Reading it
   as nanoseconds understates every number by 100x.
3. **The file is a forest, not one tree.** The first root is `0_non_assigned`,
   which carries `num_threads` and the engine buckets (`gamestate.hourly`,
   `gamestate.daily`, `gamestate.weekly`, `gamestate.monthly`,
   `interface.tick`). Every other thread contributes its own root afterwards:
   `scripted_gui.window`, `player_decision_check`, `CAI*` and so on. Because the
   roots are per-thread CPU time, a label's total can legitimately exceed the run
   duration, and a share above 100% just means the work is spread over threads.
4. **The run duration is the header's `duration_in_ms`**, which equals the first
   root's `duration`. Do not use the sum of the roots for it.

`self` is a node's own duration with its children subtracted, so the self-time
table lists the places that consumed CPU rather than the ones that merely called
them. `entry` is how many times that node was entered, which is the number to
read when asking "how often does this run".

## Sanity check the dump before trusting it

The `num_threads` field shows how many threads were captured. A dump with
`num_threads: 1` holds one thread's work, reports uniformly smaller numbers, and
is not comparable to a full run. One of ours was exactly that: 117 MB against
1.8 GB, with every category about a third lower. Check the number before
comparing two dumps.

## What the current dumps say

Two one-year unpaused runs, both 365 daily ticks: `profiler0.log` on main
(2 484.2 s, 26 threads) and `profiler2.log` on the optimization branch
(2 423.7 s, 30 threads). Self time in ms:

| Label | main | branch | change |
| --- | --- | --- | --- |
| `CAIPoliticalMinister` | 3 698 471 | 3 631 922 | -1.8% |
| `gamestate.hourly` | 1 501 313 | 1 514 620 | +0.9% |
| `ai_update` | 891 658 | 905 032 | +1.5% |
| `CAIForeignMinister` | 856 548 | 869 684 | +1.5% |
| **`gamestate.daily`** | **206 014** | **185 276** | **-10.1%** |
| `gamestate.weekly` | 117 286 | 116 469 | -0.7% |
| `gamestate.monthly` | 83 844 | 88 169 | +5.2% |
| `interface.tick` | 147 337 | 146 720 | -0.4% |

Only `gamestate.daily` moved beyond run-to-run noise, which is exactly the scope
of the energy change: it deleted the per-country daily economy recompute. Every
other bucket is unchanged, so the change is correctly targeted and the earlier
"everything got faster" reading was an artefact of the broken 1-thread dump.

The dominant costs are AI and script condition evaluation rather than the
cadence work `tick_audit.py` counts. Total (call-tree) time, branch run:

| Label | total, ms | % of run | entries |
| --- | --- | --- | --- |
| `CAICore.update_parallel` | 7 518 297 | 310% | 1 980 372 |
| `CAIPoliticalMinister` | 4 092 218 | 169% | 6 035 575 |
| `and` | 2 226 610 | 92% | 1 062 003 222 |
| `CAICore.HourlyUpdate` | 2 139 267 | 88% | 1 980 372 |
| `ai_update` | 905 032 | 37% | 8 756 |
| `or` | 744 177 | 31% | 139 765 081 |
| `if` | 632 669 | 26% | 104 753 115 |
| `ingame_update_setup` | 338 032 | 14% | 63 464 |

`and` is entered **a billion times** in one year and carries 92% of the run as
call-tree weight. The driver is the AI: `ai_update` runs on the hourly tick at
37% of the run, and the minister objects (`CAIPoliticalMinister`,
`CAIForeignMinister`, `CAIMilitaryMinister`, `CAIInteriorMinister`,
`CAIGeneral`) are invoked about six million times between them. `ingame_update_setup`
is 14% of the run over 63 464 calls, which is the weekly economy recompute doing
what it is supposed to.

Millennium Dawn did its performance work in exactly this area (its
`Performance: AI Strategy` #3644 and `Perf Improvements Pt 1` #3632), and the
pattern there is to replace heavy triggers in `ai_strategy` `enable` blocks with
cached daily variables. That, not the on_actions cadence, is where the next
large win is.

## mdredux against Millennium Dawn

The same one-year unpaused run on the same machine, `profilerMD.log` on MD
against `profiler2.log` on our branch. Different mods make the totals indicative
rather than exact, but the shared script labels and the engine buckets are
directly comparable, and they are not close.

| Bucket | mdredux per day | MD per day | ratio |
| --- | --- | --- | --- |
| `gamestate.hourly` | 4 150 ms | 3 268 ms | 1.26 |
| `gamestate.daily` | 508 ms | 885 ms | **0.57** |
| `gamestate.weekly` | 319 ms | 105 ms | **3.02** |
| `gamestate.monthly` | 242 ms | 75 ms | **3.18** |
| `interface.tick` | 402 ms | 132 ms | **3.03** |

A full in-game day costs us **6.64 s against MD's 5.13 s: we are 29% slower**.
Where we are much cheaper than MD is the daily tick, and that is the energy
change plus having moved work out of it.

The script side is the real story. Self time over the run:

| Label | mdredux | MD | ratio |
| --- | --- | --- | --- |
| `scripted_gui_ai` | 195 955 | 36 982 | **5.30** |
| `country.calc_modifier` | 71 650 | 21 901 | 3.27 |
| `has_idea` | 84 746 | 31 824 | 2.66 |
| `check_variable` | 140 382 | 92 915 | 1.51 |
| `is_in_array` | 235 276 | 129 527 | 1.82 |
| `any_other_country` | 139 811 self, 348 479 total | ~1 | **never used** |
| `any_country` | 41 280 self, 114 463 total | ~0 | **never used** |
| `owns_state` | 67 947 | 1 075 | **63** |
| `has_war_with` | 52 970 | 7 241 | 7.3 |

`CAIPoliticalMinister` is called 6 081 897 times by MD and 6 035 575 times by us,
so the engine drives both equally; ours costs 3 631 922 ms against MD's
1 984 005 ms. The engine asks the same questions, our script answers them twice
as expensively.

### Why: country scans in scripted GUIs

Counting `any_country`, `any_other_country` and `every_country` across
`common/scripted_guis`:

| | mdredux | MD |
| --- | --- | --- |
| scripted GUI files | 53 | 52 |
| `ai_enabled` | 32 | 51 |
| `ai_will_do` | 166 | 153 |
| **country scans** | **78** | **0** |

MD never scans the country list inside a scripted GUI. We do it 78 times, and
`arctic_scripted_gui.txt` holds 65 of them, including chains of 19 and 18
identical scans in a row.

### Fixed: `any_country` + `is_in_array` becomes `any_of_scopes`

**Measured afterwards: no win, and the reason matters.** The next run
(`profiler3.log`) shows `any_country` 41 280 -> 42 558 ms and `is_in_array`
235 276 -> 228 223 ms, both inside run-to-run noise. The 24 sites were cold: the
nuke-chance effect fires rarely and the tooltip triggers only evaluate when a
panel is open, so nothing the AI pays on every tick went through them. The change
is still correct and still removes work, but it is not where the time is.

The lesson for the next target: pick sites by the profile, not by counting
occurrences, and check after the change whether the label actually moved.

`any_of_scopes` iterates the array itself, so the scan and the membership test
both disappear. It is already used 387 times in this mod and 319 in MD, and MD's
`MD_achievements.txt:321` shows the shape:

```
any_of_scopes = {
    array = global.european_nations
    check_variable = { THIS.gdp_total > ROOT.gdp_total }
}
```

Twenty-four sites were rewritten, 23 in `arctic_scripted_gui.txt` and one in
`00_money_system.txt`. Each was

```
any_country = {
    is_in_array = { array = X value = THIS }
    <other conditions>
}
```

and is now `any_of_scopes = { array = X <other conditions> }`. Only blocks whose
`is_in_array` sits directly under the `any_country` were touched; the 80 where it
is nested inside `NOT` or uses a different `value` were left alone. Where nothing
else was in the block, `always = yes` was added, which keeps the original meaning
of "the array is not empty".

One site keeps `NOT = { has_war_with = PREV }` inside the `any_of_scopes`. `ROOT`
inside `any_of_scopes` is proven by existing usage in both mods; `PREV` is the
same scope mechanism but has no example yet, so that tooltip is worth a look in
game.

### Next target

The gaps below are against `profilerMD.log`, self time in ms, sorted by how much
more we spend. Script-controllable rows are marked.

| Label | ours | MD | ratio | entries ours vs MD |
| --- | --- | --- | --- | --- |
| `CAIPoliticalMinister` | 3 666 797 | 1 984 005 | 1.85 | 5 977 081 vs 6 081 897 (engine, self time) |
| `gamestate.hourly` | 1 509 408 | 1 202 783 | 1.25 | engine bucket |
| **`scripted_gui_ai`** | **226 014** | **36 982** | **6.11** | 1 958 560 vs 1 992 801 |
| `ai_update` | 885 346 | 697 110 | 1.27 | engine |
| **`any_other_country`** | **143 217** | **1** | - | 3 461 271 vs **8** |
| `and` | 528 606 | 417 263 | 1.27 | 1 061 349 243 vs 856 260 138 |
| **`is_in_array`** | **228 223** | **129 527** | **1.76** | 157 193 932 vs 80 080 415 |
| `interface.tick` | 138 236 | 48 498 | 2.85 | engine bucket |
| `gamestate.weekly` | 107 650 | 38 573 | 2.79 | engine bucket |
| **`owns_state`** | **69 891** | **1 075** | **65** | 313 672 991 vs 5 168 132 |
| **`has_idea`** | **87 286** | **31 824** | **2.74** | 223 929 866 vs 71 793 374 |
| **`check_variable`** | **143 419** | **92 915** | **1.54** | 152 250 104 vs 106 828 548 |
| **`has_war_with`** | **56 833** | **7 241** | **7.8** | 175 589 401 vs 25 493 789 |
| `gamestate.monthly` | 77 112 | 27 745 | 2.78 | engine bucket |
| **`country.calc_modifier`** | **66 638** | **21 901** | **3.04** | 96 725 vs 32 592 |
| **`any_country`** | **42 558** | **13** | - | 1 127 381 vs **332** |
| **`energy_scripted_gui`** | **40 965** | **13** | - | 8 837 vs 9 002, same count, more per call |

Read the `entries` column before the milliseconds. `CAIPoliticalMinister` is
called the same number of times by both mods, so its 1.68 s gap is engine time
proportional to what the country holds; there is no trigger to edit. Where the
entry counts differ by 10x or 1000x, the cost is ours to remove:
`any_other_country`, `any_country`, `owns_state` and `has_war_with` are country
iterations that MD simply does not perform, and `has_idea` is called three times
as often.

The hottest single path under `scripted_gui_ai` is
`and > root > not` at 24 876 ms, with `influence_higher_10` and `is_influencer`
(`common/scripted_triggers/00_influence_scripted_triggers.txt:2,492`) repeated
twice in the stack. Those two probe seven array slots each, so every AI test
costs about twenty checks. They are the first thing to look at for
`scripted_gui_ai`, along with the `ai_test_interval` of the GUIs that use them.


