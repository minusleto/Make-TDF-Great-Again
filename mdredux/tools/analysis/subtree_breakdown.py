#!/usr/bin/env python3
"""
subtree_breakdown.py - Every cost hiding under one engine node in a profiler dump.

The top-level profile tells you an engine node is expensive, and then you are
stuck: its own children are often other engine calls, and the script work is
buried several levels down. This walks the whole subtree under a named node,
however deep, and reports every label that consumed time inside it, so the answer
is a ranked list instead of a screenshot of the first twenty children.

Usage
    python tools/analysis/subtree_breakdown.py profiler.log --under CAIPoliticalMinister
    python tools/analysis/subtree_breakdown.py profiler.log --under CAIPoliticalMinister --top 60
    python tools/analysis/subtree_breakdown.py profiler.log --under ai_update --csv out.csv

`total` is the node's own duration including everything beneath it, summed over
every instance in the dump. `self` subtracts the children, so a label with a large
total and a small self is a caller rather than a consumer: read the self column to
find the work, and the total column to find the branch.

Durations are in 100 ns ticks and are per-thread CPU, so with several threads a
label's total can exceed wall-clock run time. The header reports wall time, and
the ratio between the two is the useful scale.
"""
import argparse
import re
import sys
from collections import defaultdict

LINE_RE = re.compile(r'^"([^"]+)"\s*:\s*(.*)$')
ID_RE = re.compile(r'^\d+_')
DUR_RE = re.compile(r'"duration"\s*:\s*(\d+)')
ENT_RE = re.compile(r'"entry"\s*:\s*(\d+)')
TICKS_TO_MS = 1e-4


def breakdown(path, target, top, csv_path, quiet=False):
    agg = defaultdict(lambda: [0.0, 0.0, 0, 0])  # label -> total, self, nodes, entries
    stack = []          # [label, duration, entry, parent_is_target, inside_target, child_total]
    target_nodes = 0
    target_total = 0.0
    wall_ms = None
    roots = 0

    def close(node):
        label, duration, entry, _p, inside, child_total = node
        if label == target:
            nonlocal target_nodes, target_total
            target_nodes += 1
            target_total += duration
            return
        if inside:
            a = agg[label]
            a[0] += duration
            a[1] += duration - child_total
            a[2] += 1
            a[3] += entry

    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            s = raw.strip()
            if wall_ms is None and '"duration_in_ms"' in s:
                m = re.search(r'"duration_in_ms"\s*:\s*(\d+)', s)
                if m:
                    wall_ms = int(m.group(1))
            # The scalar lines inside a node also look like `"key" : value`, so they
            # have to be claimed before the node pattern sees them.
            if s.startswith('"duration"'):
                if stack:
                    m2 = DUR_RE.search(s)
                    if m2:
                        stack[-1][1] = int(m2.group(1))
                continue
            if s.startswith('"entry"'):
                if stack:
                    m2 = ENT_RE.search(s)
                    if m2:
                        stack[-1][2] = int(m2.group(1))
                continue
            m = LINE_RE.match(s)
            if m:
                label = ID_RE.sub('', m.group(1))
                rest = m.group(2)
                opens = "{" in rest
                closes = "}" in rest
                if opens:
                    roots += 1 if not stack else 0
                    parent_is_target = bool(stack) and stack[-1][0] == target
                    inside = parent_is_target or (stack[-1][4] if stack else False)
                    d = DUR_RE.search(rest)
                    e = ENT_RE.search(rest)
                    node = [label, int(d.group(1)) if d else 0,
                            int(e.group(1)) if e else 0, parent_is_target, inside, 0]
                    stack.append(node)
                    if closes:
                        node = stack.pop()
                        close(node)
                        if stack:
                            stack[-1][5] += node[1]
                continue
            if s == "}" or s.startswith("}"):
                if stack:
                    node = stack.pop()
                    close(node)
                    if stack:
                        stack[-1][5] += node[1]

    if not quiet:
        print("subtree breakdown under: %s" % target)
        if wall_ms:
            print("wall-clock run: %.1f s | target appeared %d times, %.1f s of CPU"
                  % (wall_ms / 1000.0, target_nodes, target_total * TICKS_TO_MS / 1000.0))
        print()
    rows = sorted(agg.items(), key=lambda kv: -kv[1][0])
    if csv_path:
        with open(csv_path, "w", encoding="utf-8", newline="") as fh:
            fh.write("label,total_ms,self_ms,nodes,entries\n")
            for label, (tot, slf, n, e) in rows:
                fh.write("%s,%.1f,%.1f,%d,%d\n" % (label.replace(",", ";"),
                                                   tot * TICKS_TO_MS, slf * TICKS_TO_MS, n, e))
    if not quiet:
        print("%12s %12s %9s %13s  %s" % ("total_ms", "self_ms", "nodes", "entries", "label"))
        for label, (tot, slf, n, e) in rows[:top]:
            print("%12.1f %12.1f %9d %13d  %s"
                  % (tot * TICKS_TO_MS, slf * TICKS_TO_MS, n, e, label))
    return rows, target_total * TICKS_TO_MS, wall_ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--under", required=True, help="engine node label, e.g. CAIPoliticalMinister")
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--csv")
    a = ap.parse_args()
    rows, total, wall = breakdown(a.log, a.under, a.top, a.csv)
    print()
    print("%d distinct labels under %s" % (len(rows), a.under))
    if wall:
        print("target CPU is %.1f%% of wall time" % (total / wall * 100.0))


if __name__ == "__main__":
    main()
