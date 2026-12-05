#!/usr/bin/env python3
"""
reorder_conditions.py - Evaluate cheap trigger conditions before expensive sweeps.

In a list of conditions inside `visible`, `available` or `should_show`, an `any_state`
or `any_country` sweep costs milliseconds while a flag or a threat check costs
microseconds. The engine walks the list in order, so a sweep placed first runs for
every country even when the cheap test that follows would have rejected it.

Reordering an AND cannot change its result, only the order of evaluation, so this
is a pure move. The tool proves that before writing: the braces must match and the
sorted set of non-blank lines must be identical afterwards.

It works on whole lines, never on character spans. Two earlier attempts at this
failed for exactly that reason: re-indenting children lost the original layout, and
brace-span replacement glued adjacent lines together. Both were caught by the
line-set check before anything was written.

Usage
    python tools/analysis/reorder_conditions.py --check            # report only
    python tools/analysis/reorder_conditions.py --write
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CHEAP = re.compile(r'^(has_war|threat|has_global_flag|has_country_flag|has_country_flag|is_ai|original_tag|tag|'
                   r'is_major|has_dlc|difficulty|has_game_rule|is_subject|num_owned_states|has_completed_focus|'
                   r'has_government|has_elections|is_coastal|check_variable|has_idea|has_tech|has_opinion|'
                   r'is_civil_war|has_civil_war|surrender_progress)$')
SCAN = re.compile(r'^(any_state|any_owned_state|any_controlled_state|any_country|any_other_country|any_enemy_country|'
                  r'any_neighbor_country|every_state|every_owned_state|every_country|every_other_country)$')
# visible/available/should_show are condition lists; OR, AND, limit and trigger are
# pure boolean lists too, so a cheap-first order is equally valid inside them.
# modifier and ai_will_do are included on the strength of the wiki's own statement that
# the value arguments (add, base, factor) can sit anywhere within a modifier with almost
# no difference, so moving a condition ahead of them cannot change the weight while moving
# it ahead of a country sweep is the point. They are not in CHEAP, so they keep their order.
BLOCKS = ("visible", "available", "should_show", "OR", "AND", "limit", "trigger",
          "any_country", "any_other_country", "any_enemy_country", "any_neighbor_country",
          "any_allied_country", "every_country", "every_other_country",
          "modifier", "ai_will_do")
KEYLINE = re.compile(r'^([ \t]*)([A-Za-z_][\w]*)\s*=')


def block_end(lines, start):
    depth = 0
    for i in range(start, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth <= 0:
            return i
    return len(lines) - 1


def children(lines, open_line, close_line):
    """(start, end, key) per direct child, in line terms."""
    out = []
    i = open_line + 1
    while i < close_line:
        if not lines[i].strip() or lines[i].lstrip().startswith("#"):
            i += 1
            continue
        m = KEYLINE.match(lines[i])
        if not m:
            return None                      # something unusual: refuse this block
        key = m.group(2)
        if "{" in lines[i]:
            end = block_end(lines, i)
            if end > close_line:
                return None
        else:
            end = i
        out.append((i, end, key))
        i = end + 1
    return out


def process(path, write):
    raw = open(path, encoding="utf-8-sig", errors="replace").read()
    lines = raw.split("\n")
    edits = []
    for i, line in enumerate(lines):
        m = re.match(r'^[ \t]*(' + "|".join(BLOCKS) + r')\s*=\s*\{\s*$', line)
        if not m:
            continue
        close = block_end(lines, i)
        kids = children(lines, i, close)
        if not kids or len(kids) < 2:
            continue
        if not SCAN.match(kids[0][2]):
            continue
        cheap = [k for k in kids if CHEAP.match(k[2])]
        if not cheap:
            continue
        rest = [k for k in kids if not CHEAP.match(k[2])]
        order = cheap + rest
        if [k[2] for k in order] == [k[2] for k in kids]:
            continue
        s0 = kids[0][0]
        s1 = kids[-1][1]
        body = []
        for a, b, _ in order:
            body.extend(lines[a:b + 1])
        edits.append((s0, s1, body, i + 1))
    if not edits:
        return None
    new = list(lines)
    for s0, s1, body, ln in reversed(edits):
        new[s0:s1 + 1] = body
    joined = "\n".join(new)
    if joined.count("{") != raw.count("{") or joined.count("}") != raw.count("}"):
        return ("BRACE", edits, None)
    if sorted(x for x in joined.split("\n") if x.strip()) != sorted(x for x in raw.split("\n") if x.strip()):
        return ("LINES", edits, None)
    if write:
        bom = raw.startswith("\ufeff")
        crlf = "\r\n" in open(path, "rb").read().decode("utf-8", "replace")
        out = joined.replace("\n", "\r\n") if crlf else joined
        if bom:
            out = "\ufeff" + out
        open(path, "wb").write(out.encode("utf-8"))
    return ("OK", edits, joined)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    total = 0
    for dp, _, fs in os.walk(os.path.join(ROOT, "common")):
        for f in fs:
            if not f.endswith(".txt"):
                continue
            p = os.path.join(dp, f)
            raw = open(p, encoding="utf-8-sig", errors="replace").read()
            if "visible" not in raw and "available" not in raw:
                continue
            r = process(p, a.write)
            if not r:
                continue
            status, edits, _ = r
            rel = os.path.relpath(p, ROOT)
            print("%-9s %-58s %d block(s) at %s" % (status, rel, len(edits), [e[3] for e in edits]))
            if status == "OK":
                total += len(edits)
            elif status == "LINES":
                print("          refused: line set would change")
    print("\nblocks reordered: %d%s" % (total, "" if a.write else "   (dry run, pass --write)"))


if __name__ == "__main__":
    main()
