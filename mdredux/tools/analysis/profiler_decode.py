#!/usr/bin/env python3
"""
profiler_decode.py - Read a Hearts of Iron IV profiler.log and report where the
time actually went.

The in-game `profile` command writes a pretty-printed tree. Each node is
`"<id>_<label>" : { "duration" : <ns>, "entry" : <n> }`, where the id is unique
per node, so the same script location appears under a new id every time and the
raw log has millions of distinct nodes. Stripping the id and aggregating by
label is what turns the dump into an answer.

This is a streaming, line-oriented reader. It never loads the file as JSON, so a
1.8 GB dump is fine; the web visualiser at
https://economic-crisis.github.io/WebTools/profiler_visualizer/profiler_visualizer.html
does the same job in a browser but needs the whole file in memory.

Usage
    python tools/analysis/profiler_decode.py <profiler.log>
    python tools/analysis/profiler_decode.py profiler.log --top 40
    python tools/analysis/profiler_decode.py profiler.log --folded out.folded --min-ms 1
    python tools/analysis/profiler_decode.py profiler.log --json out.json

`--folded` writes folded stacks, which speedscope.app and flamegraph.pl read
directly. `--min-ms` prunes stacks below that self time, so the file stays
usable; a full dump has millions of them.

`self` is the node's own duration with its children subtracted, so the self-time
table is the list of places that actually consumed CPU rather than the list of
functions that merely called them. `total` includes children.
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict

LINE_RE = re.compile(r'^"([^"]+)"\s*:\s*(.*)$')
ID_RE = re.compile(r'^\d+_')
# Node durations are in 100 ns ticks, not nanoseconds: the header's
# duration_in_ms is exactly duration / 1e7, i.e. duration * 100ns / 1e6.
TICKS_TO_MS = 1e-4


class Node:
    __slots__ = ("label", "total", "entry", "child_sum", "depth")

    def __init__(self, label, depth):
        self.label = label
        self.total = 0
        self.entry = 0
        self.child_sum = 0
        self.depth = depth


def decode(path, min_self_ns=None, folded_path=None, progress=True, subtree=None,
           subtree_min_ms=0.0):
    """Stream the dump. Returns (aggregate, root_total_ns, stats)."""
    total = defaultdict(int)
    self_time = defaultdict(int)
    nodes = defaultdict(int)
    entry_sum = defaultdict(int)
    max_depth = defaultdict(int)
    edges = defaultdict(int)
    sub_total = defaultdict(int)
    sub_self = defaultdict(int)

    stack = []
    root_total = 0
    root_label = None
    header_ms = None
    num_threads = None
    roots = 0
    size = os.path.getsize(path)
    folded = open(folded_path, "w", encoding="utf-8", newline="\n") if folded_path else None
    folded_lines = 0
    lines = 0

    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            lines += 1
            if progress and lines % 2000000 == 0:
                print(f"  ... {lines // 1000000}M lines", file=sys.stderr)
            line = raw.strip()
            if not line:
                continue

            if line.startswith('"'):
                match = LINE_RE.match(line)
                if match:
                    key, value = match.group(1), match.group(2)
                    if value.startswith("{"):
                        label = ID_RE.sub("", key)
                        node = Node(label, len(stack))
                        if not stack:
                            node.total = 0
                        stack.append(node)
                    elif stack:
                        leaf = value.rstrip(",").strip()
                        if key == "duration":
                            try:
                                stack[-1].total = int(leaf)
                            except ValueError:
                                pass
                        elif key == "entry":
                            try:
                                stack[-1].entry = int(leaf)
                            except ValueError:
                                pass
                        elif key == "num_threads" and num_threads is None:
                            try:
                                num_threads = int(leaf)
                            except ValueError:
                                pass
                    else:
                        leaf = value.rstrip(",").strip()
                        if key == "duration_in_ms" and header_ms is None:
                            try:
                                header_ms = int(leaf)
                            except ValueError:
                                pass

            if "}" in line:
                for _ in range(line.count("}")):
                    if not stack:
                        break
                    node = stack.pop()
                    own = node.total - node.child_sum
                    if own < 0:
                        own = 0
                    label = node.label
                    total[label] += node.total
                    self_time[label] += own
                    nodes[label] += 1
                    entry_sum[label] += node.entry
                    if node.depth > max_depth[label]:
                        max_depth[label] = node.depth
                    if stack:
                        stack[-1].child_sum += node.total
                        edges[(stack[-1].label, label)] += node.total
                        if subtree is not None:
                            for _i, _n in enumerate(stack):
                                if _n.label == subtree:
                                    path = " > ".join(m.label for m in stack[_i + 1:]) or "(direct)"
                                    sub_total[path] += node.total
                                    sub_self[path] += own
                                    break
                    else:
                        roots += 1
                        if roots == 1:
                            root_total = node.total
                            root_label = label
                    if folded is not None and own >= (min_self_ns or 0):
                        names = [n.label for n in stack]
                        names.append(label)
                        folded.write(";".join(names) + " " + str(own) + "\n")
                        folded_lines += 1

    if folded is not None:
        folded.close()
    stats = {
        "lines": lines,
        "bytes": size,
        "root_label": root_label,
        "root_total_ticks": root_total,
        "root_total_ms": root_total * TICKS_TO_MS,
        "duration_ms": header_ms,
        "num_threads": num_threads,
        "roots": roots,
        "distinct_labels": len(total),
        "folded_lines": folded_lines,
    }
    agg = {
        "total": total,
        "self": self_time,
        "nodes": nodes,
        "entries": entry_sum,
        "depth": max_depth,
        "edges": edges,
        "subtotal": sub_total,
        "subself": sub_self,
    }
    run_ms = header_ms if header_ms else root_total * TICKS_TO_MS
    return agg, run_ms, stats


def render(agg, run_ms, stats, top, who=(), subtree=None):
    out = []
    add = out.append
    add(f"profiler dump: {stats['root_label']}  run {run_ms / 1000:,.1f} s "
        f"({stats['duration_ms'] or 0:,} ms)")
    add(f"  file {stats['bytes'] / 1e6:,.0f} MB, {stats['lines']:,} lines, "
        f"{stats['distinct_labels']:,} distinct labels after stripping node ids")
    add(f"  threads {stats['num_threads']}, root trees in file {stats['roots']}")
    if stats["folded_lines"]:
        add(f"  folded stacks written: {stats['folded_lines']:,}")
    add("  durations are per-thread CPU time in 100 ns ticks, so a label can add up")
    add("  past the run time when the work is spread over threads.")
    add("")
    total = agg["total"]
    self_time = agg["self"]
    nodes = agg["nodes"]
    entries = agg["entries"]
    edges = agg["edges"]

    for wanted in who:
        add(f"=== who calls {wanted} ===")
        add(f"{'ms under it':>14}  {'entries':>14}  caller")
        parents = sorted(
            ((value, parent) for (parent, child), value in edges.items() if child == wanted),
            reverse=True,
        )[:top]
        if not parents:
            add("  (no edges; check the label spelling)")
        for value, parent in parents:
            add(f"{value * TICKS_TO_MS:>14,.1f}  {entries.get(parent, 0):>14,}  {parent[:110]}")
        add("")

    def show(title):
        add(f"=== {title} ===")
        add(f"{'ms':>14}  {'% of run':>9}  {'nodes':>10}  {'entries':>14}  label")
        ranked = sorted(self_time.items(), key=lambda kv: -kv[1])[:top]
        for label, value in ranked:
            pct = (value * TICKS_TO_MS / run_ms * 100) if run_ms else 0
            add(f"{value * TICKS_TO_MS:>14,.1f}  {pct:>8.1f}%  {nodes[label]:>10,}  "
                f"{entries[label]:>14,}  {label[:110]}")
        add("")

    show("self time (where the CPU went)")
    add(f"=== total time (call-tree weight) ===")
    add(f"{'ms':>14}  {'% of run':>9}  {'nodes':>10}  {'entries':>14}  label")
    for label, value in sorted(total.items(), key=lambda kv: -kv[1])[:top]:
        pct = (value * TICKS_TO_MS / run_ms * 100) if run_ms else 0
        add(f"{value * TICKS_TO_MS:>14,.1f}  {pct:>8.1f}%  {nodes[label]:>10,}  "
            f"{entries[label]:>14,}  {label[:110]}")
    add("")
    if subtree:
        add(f"=== under {subtree}: paths by total time ===")
        add(f"{'ms':>14}  {'own ms':>12}  path below the root")
        for path, value in sorted(agg["subtotal"].items(), key=lambda kv: -kv[1])[:top]:
            own = agg["subself"].get(path, 0) * TICKS_TO_MS
            add(f"{value * TICKS_TO_MS:>14,.1f}  {own:>12,.1f}  {path[:104]}")
        add("")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", help="path to profiler.log")
    parser.add_argument("--top", type=int, default=25, help="rows per table (default 25)")
    parser.add_argument("--folded", metavar="PATH", help="write folded stacks for speedscope/flamegraph.pl")
    parser.add_argument("--min-ms", type=float, default=0.0,
                        help="with --folded, drop stacks whose self time is below this (ms)")
    parser.add_argument("--json", metavar="PATH", help="write the aggregate tables as JSON")
    parser.add_argument("--who", action="append", default=[], metavar="LABEL",
                        help="also print the callers of this label; repeatable")
    parser.add_argument("--subtree", metavar="LABEL",
                        help="also break this label's subtree down by full path")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.log):
        print(f"not a file: {args.log}", file=sys.stderr)
        return 2

    agg, root_total, stats = decode(
        args.log,
        min_self_ns=int(args.min_ms * 1e6) if args.folded else None,
        folded_path=args.folded,
        progress=not args.quiet,
        subtree=args.subtree,
    )
    print(render(agg, root_total, stats, args.top, args.who, args.subtree))

    if args.json:
        payload = {
            "stats": stats,
            "labels": [
                {
                    "label": label,
                    "total_ms": agg["total"][label] * TICKS_TO_MS,
                    "self_ms": agg["self"][label] * TICKS_TO_MS,
                    "nodes": agg["nodes"][label],
                    "entries": agg["entries"][label],
                    "depth": agg["depth"][label],
                }
                for label in sorted(agg["total"], key=lambda k: -agg["self"][k])
            ],
            "edges": [
                {"parent": parent, "child": child, "total_ms": value * TICKS_TO_MS}
                for (parent, child), value in agg["edges"].items()
            ],
        }
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
