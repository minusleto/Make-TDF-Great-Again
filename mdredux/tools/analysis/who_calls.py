#!/usr/bin/env python3
"""
who_calls.py - Which script labels are responsible for a given engine node.

A self-time table tells you that `any_other_country` or `custom_trigger_tooltip`
costs tens of seconds and then leaves you stuck, because a primitive appears all
over the mod and the dump only says how much it cost in total. This walks the same
tree and attributes every occurrence of the named label to its parent, so the cost
comes back grouped by the script that caused it.

Usage
    python tools/analysis/who_calls.py profiler.log --label any_other_country
    python tools/analysis/who_calls.py profiler.log --label is_in_array --top 30

Durations are 100 ns ticks of per-thread CPU, so with several threads a total can
exceed wall-clock run time; the header prints wall time for scale.

Like subtree_breakdown.py this is line-oriented and never loads the dump as JSON.
The scalar lines inside a node (`"duration"`, `"entry"`) look exactly like the node
pattern, so they are claimed first; getting that order wrong makes every total read
zero without raising anything.
"""
import argparse
import re
from collections import defaultdict

LINE_RE = re.compile(r'^"([^"]+)"\s*:\s*(.*)$')
ID_RE = re.compile(r'^\d+_')
DUR_RE = re.compile(r'"duration"\s*:\s*(\d+)')
ENT_RE = re.compile(r'"entry"\s*:\s*(\d+)')
TICKS_TO_MS = 1e-4

# The direct parent of a condition is almost always a boolean connective, which
# names no script. Skipping these reports the nearest label that does.
PRIMITIVES = {
    "and", "or", "not", "if", "else", "else_if", "hidden_trigger", "trigger",
    "limit", "modifier", "root", "this", "from", "prev", "custom_trigger_tooltip",
    "meta_trigger", "hidden_effect",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--label", required=True)
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()

    agg = defaultdict(lambda: [0.0, 0, 0])   # parent label -> ms, occurrences, entries
    stack = []                                # [label, duration, entry]
    total = 0.0
    occurrences = 0
    wall = None

    with open(a.log, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            s = raw.strip()
            if wall is None and '"duration_in_ms"' in s:
                m = re.search(r'"duration_in_ms"\s*:\s*(\d+)', s)
                if m:
                    wall = int(m.group(1))
            if s.startswith('"duration"'):
                if stack:
                    m = DUR_RE.search(s)
                    if m:
                        stack[-1][1] = int(m.group(1))
                continue
            if s.startswith('"entry"'):
                if stack:
                    m = ENT_RE.search(s)
                    if m:
                        stack[-1][2] = int(m.group(1))
                continue
            if s.startswith("}"):
                if stack:
                    label, dur, ent = stack.pop()
                    if label == a.label:
                        total += dur
                        occurrences += 1
                        parent = "(root)"
                        for frame in reversed(stack):
                            if frame[0] not in PRIMITIVES:
                                parent = frame[0]
                                break
                        rec = agg[parent]
                        rec[0] += dur
                        rec[1] += 1
                        rec[2] += ent
                continue
            m = LINE_RE.match(s)
            if m and "{" in m.group(2):
                stack.append([ID_RE.sub('', m.group(1)), 0, 0])

    print("label: %s" % a.label)
    if wall:
        print("wall-clock run: %.1f s | occurrences: %d | %.1f s of CPU"
              % (wall / 1000.0, occurrences, total * TICKS_TO_MS / 1000.0))
    print()
    print("%12s %9s %13s  %s" % ("ms", "count", "entries", "calling label"))
    for parent, (ms, cnt, ent) in sorted(agg.items(), key=lambda kv: -kv[1][0])[:a.top]:
        print("%12.1f %9d %13d  %s" % (ms * TICKS_TO_MS, cnt, ent, parent))


if __name__ == "__main__":
    main()
