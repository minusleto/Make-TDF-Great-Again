"""Команды eng_nav: map, ls, find, show, ctx, branch, hooks, refs, loc."""
from __future__ import annotations

import argparse
import bisect
import fnmatch
import re
import sys
from typing import Dict, List, Optional, Sequence, Set, Tuple

from eng_nav_lib import lint as eng_lint
from eng_nav_lib.core import (
    CTX_KIND,
    Def,
    EVENT_SUBKEY_RE,
    FLAG_RE,
    FileInfo,
    Hit,
    Index,
    LOC_DIR,
    MD,
    SEARCH_SUFFIXES,
    SHARED_LOC_FILES,
    TOKEN_BYTES,
    TOKEN_RE,
    cut,
    focus_positions,
    iter_files,
    iter_refs,
    parse_loc,
    read_lines,
    search_token,
    strip_loc,
)
def fmt_tok(size: int) -> str:
    tok = size / TOKEN_BYTES
    return f"{tok / 1000:.0f}k" if tok >= 9500 else f"{tok / 1000:.1f}k"


def span_runs(defs: Sequence["Def"], gap: int = 300) -> List[Tuple[int, int, int]]:
    """Кластеры определений: (начало первого, конец последнего, число). Разрозненные куски не склеиваются."""
    out: List[Tuple[int, int, int]] = []
    for d in sorted(defs, key=lambda x: x.start):
        if out and d.start - out[-1][1] <= gap:
            out[-1] = (out[-1][0], max(out[-1][1], d.end), out[-1][2] + 1)
        else:
            out.append((d.start, d.end, 1))
    return out


def runs(nums: Sequence[int], gap: int = 60) -> List[Tuple[int, int, int]]:
    """Склеивает номера строк в кластеры (начало, конец, число)."""
    out: List[Tuple[int, int, int]] = []
    for n in sorted(nums):
        if out and n - out[-1][1] <= gap:
            out[-1] = (out[-1][0], n, out[-1][2] + 1)
        else:
            out.append((n, n, 1))
    return out


def run_text(rs: Sequence[Tuple[int, int, int]]) -> str:
    return " ".join((f"{a}-{b}" if a != b else f"{a}") + (f"({n})" if n > 1 else "") for a, b, n in rs)


def cmd_map(ix: Index, args: argparse.Namespace) -> int:
    print(f"ENG map  (корень: {ix.root}; пути от {MD}/; ≈токены = байты/{TOKEN_BYTES})")
    print("alias      строк  ≈ток  путь | роль")
    total = 0
    for info in ix.files:
        spec = info.spec
        if spec.prefixes:
            continue
        if not info.exists:
            print(f"{spec.alias:9s}  ОТСУТСТВУЕТ  {info.path}")
            continue
        total += info.size
        counts: Dict[str, int] = {}
        for d in info.defs:
            counts[d.kind] = counts.get(d.kind, 0) + 1
        extra = ", ".join(f"{n} {k}" for k, n in counts.items())
        if spec.kind == "focus":
            secs = sum(1 for h in info.headers if any(d.section == h[1] for d in info.defs))
            extra += f", {secs} секций"
        role = f"{spec.role}" + (f" [{extra}]" if extra else "")
        warn = f"  !баланс скобок: {info.unbalanced}" if info.unbalanced else ""
        print(f"{spec.alias:9s} {info.lines:6d} {fmt_tok(info.size):>5s}  {info.path} | {role}{warn}")
    print(f"итого ядро ≈{fmt_tok(total)} токенов — целиком не читать; открывать через ls/find/show/ctx")
    print("\nENG-фрагменты в общих файлах (диапазоны строк: начало-конец(число), кластеры):")
    for info in ix.files:
        if info.spec.prefixes and info.exists:
            if info.defs:
                print(f"  {info.path}: идеи ENG_ @ {run_text(span_runs(info.defs))}")
    base = ix.root / LOC_DIR
    for name in SHARED_LOC_FILES:
        p = base / name
        if not p.is_file():
            continue
        nums = [e.line for e in parse_loc(p, name, only_eng=True)]
        if nums:
            print(f"  localisation/english/{name}: ключи ENG_/eng_ @ {run_text(runs(nums, 40))}")
    print("  спрайты ENG: interface/MD_ideas_alt.gfx (GFX_idea_<picture>), MD_eventpictures_alt.gfx, MD_decisions_alt.gfx — искать: refs <имя>")
    return 0


def title_text(ix: Index, d: Def, limit: int = 48) -> str:
    e = ix.title_of(d)
    return f'"{cut(strip_loc(e.text), limit)}"' if e else ""


def match_sections(info: FileInfo, needle: str) -> List[Tuple[str, int, int]]:
    """Секции файла (название, первая строка, последняя) с учётом только тех, где есть определения."""
    heads = info.headers
    secs: List[Tuple[str, int, int]] = []
    names_with_defs = {d.section for d in info.defs}
    for i, (ln, name) in enumerate(heads):
        end = heads[i + 1][0] - 1 if i + 1 < len(heads) else info.lines
        if info.spec.kind in ("event", "focus", "idea") and name not in names_with_defs and not any(
                d.section.endswith(":" + name) for d in info.defs):
            continue
        secs.append((name, ln, end))
    if needle:
        n = needle.lower()
        secs = [s for s in secs if n in s[0].lower()]
    return secs


def cmd_ls(ix: Index, args: argparse.Namespace) -> int:
    alias = args.alias
    infos = ix.fileinfo(alias)
    if not infos:
        known = sorted({i.spec.alias for i in ix.files})
        print(f"неизвестный alias «{alias}»; доступны: {', '.join(known)}", file=sys.stderr)
        return 2
    needle = " ".join(args.section).strip()
    if alias == "loc":
        return ls_loc(ix, infos[0], needle)
    if alias == "focus":
        return ls_focus(ix, infos[0], needle, args.limit)
    if alias == "events":
        return ls_events(ix, infos[0], needle, args.limit)
    if alias == "ideas":
        return ls_ideas(ix, needle, args.limit)
    shown = 0
    for info in infos:
        for d in info.defs:
            if needle and needle.lower() not in d.name.lower() and needle.lower() not in d.section.lower():
                continue
            if shown >= args.limit:
                print(f"… ещё есть; уточните или поднимите --limit (сейчас {args.limit})")
                return 0
            grp = f" [{d.group}]" if d.group and alias == "decisions" else ""
            print(f"{d.kind:8s} {d.name}  {d.path.rsplit('/', 1)[-1]}:{d.start}-{d.end}{grp} {title_text(ix, d)}".rstrip())
            shown += 1
    if not shown:
        for info in infos:
            print(f"{info.path}: {info.lines} строк, определений нет (читать: sed -n 'A,Bp')")
        return 0 if infos[0].exists else 1
    return 0


def ls_loc(ix: Index, info: FileInfo, needle: str) -> int:
    n = needle.lower()
    keys = sorted((e.line, e.key) for lst in ix.loc.values() for e in lst if e.path == info.path)
    rows = []
    heads = info.headers
    for i, (ln, name) in enumerate(heads):
        end = heads[i + 1][0] - 1 if i + 1 < len(heads) else info.lines
        if n and n not in name.lower():
            continue
        cnt = bisect.bisect_right([k[0] for k in keys], end) - bisect.bisect_left([k[0] for k in keys], ln)
        rows.append(f"{ln:5d}-{end:<5d} {cnt:4d}  {name}")
    print(f"{info.path}: {info.lines} строк, {len(keys)} ключей. Секции: строки, ключей, заголовок")
    print("\n".join(rows))
    return 0 if rows else 1


def outline_row(ix: Index, d: Def, pos: Dict[str, Optional[Tuple[int, int]]]) -> str:
    p = pos.get(d.name)
    xy = f"({p[0]},{p[1]})" if p else "(?)"
    pre = " & ".join("|".join(g) for g in d.extra["prereq"])  # type: ignore[union-attr]
    parts = [f"{d.name} {d.span} {xy}"]
    if pre:
        parts.append(f"<-{pre}")
    if d.extra["excl"]:
        parts.append("x:" + ",".join(d.extra["excl"]))  # type: ignore[arg-type]
    t = title_text(ix, d, 36)
    if t:
        parts.append(t)
    return " ".join(parts)


def ls_focus(ix: Index, info: FileInfo, needle: str, limit: int) -> int:
    focuses = [d for d in info.defs if d.kind == "focus"]
    secs = match_sections(info, needle)
    if not needle:
        print(f"{info.path}: {info.lines} строк, {len(focuses)} фокусов. Секции: строки | фокусов | первый фокус")
        for name, a, b in secs:
            inside = [d for d in focuses if d.section == name]
            if inside:
                print(f"{a:6d}-{b:<6d} {len(inside):4d}  {name} | {inside[0].name}")
        for d in info.defs:
            if d.kind == "shortcut":
                print(f"shortcut {d.name} -> {d.extra['target']}")
        return 0
    pos = focus_positions(ix)
    shown = 0
    for name, a, b in secs:
        inside = [d for d in focuses if d.section == name]
        if not inside:
            continue
        print(f"## {name}  {a}-{b}, {len(inside)} фокусов  (ID строки (x,y) <-prereq x:исключающие \"название\")")
        for d in inside:
            if shown >= limit:
                print(f"… обрезано на {limit}; поднимите --limit")
                return 0
            print(outline_row(ix, d, pos))
            shown += 1
    if not shown:
        print(f"секция «{needle}» не найдена; без аргумента — список секций", file=sys.stderr)
        return 1
    return 0


def ls_events(ix: Index, info: FileInfo, needle: str, limit: int) -> int:
    evs = [d for d in info.defs if d.kind == "event"]
    if not needle:
        by_ns: Dict[str, List[Def]] = {}
        for d in evs:
            by_ns.setdefault(d.name.split(".")[0], []).append(d)
        print(f"{info.path}: {info.lines} строк, {len(evs)} событий. namespace: событий | строки (кластеры) | цепочки (комментарии)")
        for ns, lst in sorted(by_ns.items(), key=lambda kv: kv[1][0].start):
            chains: List[str] = []
            for d in lst:
                if d.section and d.section not in chains:
                    chains.append(d.section)
            print(f"{ns:18s} {len(lst):3d}  {run_text(span_runs(lst))}  {cut('; '.join(chains), 100)}")
        return 0
    n = needle.lower()
    chosen = [d for d in evs if n in d.name.lower() or n in d.section.lower()]
    for d in chosen[:limit]:
        print(f"{d.name} {d.span} [{d.section}] {title_text(ix, d)}".rstrip())
    if len(chosen) > limit:
        print(f"… обрезано на {limit} из {len(chosen)}; поднимите --limit")
    return 0 if chosen else 1


def ls_ideas(ix: Index, needle: str, limit: int) -> int:
    ideas = [d for d in ix.defs if d.kind == "idea"]
    if not needle:
        print("секции идей: число | файл:строки (кластеры). Секция = группа:заголовок (Britain_ideas) или имя общего файла (AA_*)")
        groups: Dict[str, List[Def]] = {}
        for d in ideas:
            groups.setdefault(d.section or d.group, []).append(d)
        for sec, lst in groups.items():
            print(f"{len(lst):4d}  {sec}  {lst[0].path.rsplit('/', 1)[-1]}:{run_text(span_runs(lst, 120))}")
        return 0
    n = needle.lower()
    chosen = [d for d in ideas if n in d.section.lower() or n in d.name.lower()]
    for d in chosen[:limit]:
        pic = f" pic={d.extra['picture']}" if d.extra.get("picture") else ""
        print(f"{d.name} {d.path.rsplit('/', 1)[-1]}:{d.span} [{d.section}]{pic} {title_text(ix, d, 40)}".rstrip())
    if len(chosen) > limit:
        print(f"… обрезано на {limit} из {len(chosen)}; поднимите --limit")
    return 0 if chosen else 1


KIND_ORDER = {k: i for i, k in enumerate(("focus", "event", "idea", "decision", "category", "effect", "gui", "sloc"))}


def cmd_find(ix: Index, args: argparse.Namespace) -> int:
    words = [w.lower() for w in args.words]
    if not words:
        print("укажите слова для поиска", file=sys.stderr)
        return 2
    scored: List[Tuple[int, int, str, str, int, Def, str]] = []
    attached: Set[str] = set()
    for d in ix.defs:
        t = ix.title_of(d)
        ds = ix.desc_of(d)
        if t:
            attached.add(t.key)
        if ds:
            attached.add(ds.key)
        if args.kind and d.kind != args.kind:
            continue
        title = strip_loc(t.text) if t else ""
        desc = strip_loc(ds.text) if ds else ""
        hay = f"{d.name.lower()} {title.lower()} {desc.lower()} {d.section.lower()}"
        if not all(w in hay for w in words):
            continue
        if all(w in d.name.lower() for w in words):
            score = 3
        elif all(w in title.lower() for w in words):
            score = 2
        elif all(w in f"{d.name} {title} {desc}".lower() for w in words):
            score = 1
        else:
            score = 0  # совпало только по названию секции
        scored.append((-score, KIND_ORDER.get(d.kind, 99), d.path, "", d.start, d, title))
    scored.sort(key=lambda r: r[:5])
    for row in scored[: args.limit]:
        d, title = row[5], row[6]
        sec = f" [{d.section}]" if d.section else ""
        ttl = f' "{cut(title, 50)}"' if title else ""
        print(f"{d.kind:8s} {d.name}  {d.path.rsplit('/', 1)[-1]}:{d.span}{sec}{ttl}")
    if len(scored) > args.limit:
        print(f"… ещё {len(scored) - args.limit}; уточните запрос или поднимите --limit")
    extra = 0
    primary = next((i.path for i in ix.files if i.spec.kind == "loc"), "")
    if not args.kind:
        for entries in ix.loc.values():
            e = entries[0]
            if e.path != primary or e.key in attached or not all(w in f"{e.key} {e.text}".lower() for w in words):
                continue
            base = EVENT_SUBKEY_RE.match(e.key)
            if base and base.group(1) in ix.by_name:
                continue  # опция/подпись события: она уже покрыта самим событием
            if extra == 0:
                print("-- только в локализации ENG (подсказки, ключи без определения):")
            if extra >= 6:
                break
            print(f"loc      {e.key}  {e.path.rsplit('/', 1)[-1]}:{e.line} \"{cut(strip_loc(e.text), 70)}\"")
            extra += 1
    if not scored and not extra:
        print(f"«{' '.join(args.words)}»: ничего не найдено среди ID, названий и описаний ENG" + (f" (kind={args.kind})" if args.kind else "") + "; попробуйте другие слова или refs", file=sys.stderr)
        return 1
    return 0


def show_def(ix: Index, d: Def, args: argparse.Namespace) -> None:
    lines = ix.text_of(d)
    print(f"== {d.kind} {d.name}  {d.path}:{d.start}-{d.end}" + (f"  [{d.section}]" if d.section else ""))
    shown = lines if args.all else lines[: args.max_lines]
    if args.numbers:
        print("\n".join(f"{d.start + i}\t{ln}" for i, ln in enumerate(shown)))
    else:
        print("\n".join(shown))
    if len(shown) < len(lines):
        print(f"… ещё {len(lines) - len(shown)} строк; --all покажет блок целиком")
    if not args.no_loc:
        for e in (ix.title_of(d), ix.desc_of(d)):
            if e:
                print(f"loc {e.path.rsplit('/', 1)[-1]}:{e.line}  {e.key}: \"{cut(e.text, 420)}\"")
        if d.kind == "event":
            for opt in event_options(ix, d):
                print(f"loc {opt[0]}: \"{cut(opt[1], 160)}\"")


def event_options(ix: Index, d: Def) -> List[Tuple[str, str]]:
    keys: List[str] = []
    for ln in ix.text_of(d):
        m = re.match(r"\s*name\s*=\s*\"?([\w.]+)", ln)
        if m and m.group(1) not in keys:
            keys.append(m.group(1))
    out = []
    for k in keys:
        e = ix.loc_text(k)
        out.append((k, strip_loc(e.text) if e else "— нет в локализации —"))
    return out


def resolve_defs(ix: Index, name: str, kind: str) -> List[Def]:
    found = ix.lookup(name, kind)
    if found:
        return found
    low = name.lower()
    return [d for d in ix.defs if d.name.lower() == low and (not kind or d.kind == kind)]


def suggest(ix: Index, name: str) -> List[str]:
    low = name.lower()
    near = [d.name for d in ix.defs if low in d.name.lower()]
    return sorted(set(near))[:8]


def cmd_show(ix: Index, args: argparse.Namespace) -> int:
    found = resolve_defs(ix, args.id, args.kind)
    if not found:
        hint = suggest(ix, args.id)
        print(f"ID «{args.id}» не найден среди определений ENG" + (f"; похожие: {', '.join(hint)}" if hint else "; попробуйте find/refs"), file=sys.stderr)
        return 1
    for d in found:
        show_def(ix, d, args)
    return 0


def outgoing(ix: Index, d: Def) -> Dict[str, List[str]]:
    """Что определение использует: ссылки на другие определения ENG, сгруппированные по типу."""
    lines = read_lines(ix.root / MD / d.path)
    out: Dict[str, List[str]] = {}
    for tok, key, _ln in iter_refs(lines, d.start, d.end):
        if tok == d.name or tok not in ix.by_name:
            continue
        kinds = {x.kind for x in ix.by_name[tok]}
        want = CTX_KIND.get(key)
        chosen = [k for k in kinds if k == want] or sorted(kinds)
        for k in chosen:
            bucket = out.setdefault(k, [])
            if tok not in bucket:
                bucket.append(tok)
    return out


def flags_of(ix: Index, d: Def) -> Dict[str, List[str]]:
    res: Dict[str, List[str]] = {}
    for m in FLAG_RE.finditer("\n".join(ix.text_of(d))):
        kind = {"set": "set", "clr": "clr", "has": "has", "modify": "mod"}[m.group(1)]
        bucket = res.setdefault(kind, [])
        if m.group(2) not in bucket:
            bucket.append(m.group(2))
    return res


def ref_desc(ix: Index, name: str, kind: str) -> str:
    cands = [x for x in ix.by_name.get(name, []) if x.kind == kind] or ix.by_name.get(name, [])
    return f"{name}@{cands[0].start}" if cands else name


def hit_key(ix: Index, h: Hit, token: str) -> str:
    """Ключ слева от «=» у токена в строке попадания (пусто, если токен идёт без «ключ =»)."""
    prev = prev2 = ""
    for m in TOKEN_RE.finditer(read_lines(ix.root / MD / h.path)[h.line - 1]):
        tok = m.group()
        if tok == "#":
            break
        if tok == token and prev == "=":
            return prev2
        prev2, prev = prev, tok
    return ""


def incoming(ix: Index, d: Def) -> Tuple[Dict[str, List[str]], List[Hit]]:
    """Кто ссылается на определение: определения ENG по типам + вхождения вне известных определений.

    Если имя общее у разных сущностей (фокус и идея ENG_act_2001), ссылки разводятся по ключу
    слева от «=» (focus =, add_ideas = …); при неизвестном контексте ссылка остаётся у обеих.
    """
    by_kind: Dict[str, List[str]] = {}
    outside: List[Hit] = []
    ambiguous = len({x.kind for x in ix.by_name.get(d.name, [])}) > 1
    for h in search_token(ix.root, d.name):
        if h.path == d.path and d.start <= h.line <= d.end:
            continue
        if ambiguous:
            want = CTX_KIND.get(hit_key(ix, h, d.name))
            if want and want != d.kind:
                continue
        holder = ix.def_at(h.path, h.line)
        if holder is None:
            outside.append(h)
        elif holder.name != d.name:  # одноимённое определение другого типа — не ссылка
            bucket = by_kind.setdefault(holder.kind, [])
            if holder.name not in bucket:
                bucket.append(holder.name)
    return by_kind, outside


def short_hits(hits: Sequence[Hit], per_file: int = 4, files: int = 6) -> str:
    grouped: Dict[str, List[int]] = {}
    for h in hits:
        grouped.setdefault(h.path, []).append(h.line)
    parts = []
    for path, nums in list(grouped.items())[:files]:
        more = f"+{len(nums) - per_file}" if len(nums) > per_file else ""
        parts.append(f"{path}:{','.join(str(n) for n in nums[:per_file])}{more}")
    if len(grouped) > files:
        parts.append(f"+{len(grouped) - files} файлов")
    return "; ".join(parts)


def cmd_ctx(ix: Index, args: argparse.Namespace) -> int:
    found = resolve_defs(ix, args.id, args.kind)
    if not found:
        hint = suggest(ix, args.id)
        print(f"ID «{args.id}» не найден среди определений ENG" + (f"; похожие: {', '.join(hint)}" if hint else ""), file=sys.stderr)
        return 1
    pos = focus_positions(ix) if any(d.kind == "focus" for d in found) else {}
    for d in found:
        head = f"{d.kind} {d.name}  {d.path}:{d.start}-{d.end}"
        if d.section:
            head += f"  [{d.section}]"
        xy = pos.get(d.name) if d.kind == "focus" else None
        if xy:
            head += f"  abs({xy[0]},{xy[1]}) cost={d.extra['cost']}"
        print(head)
        t, ds = ix.title_of(d), ix.desc_of(d)
        if t:
            print(f"title: {cut(strip_loc(t.text), 90)}   (loc {t.path.rsplit('/', 1)[-1]}:{t.line})")
        elif d.kind in ("focus", "idea", "decision", "event"):
            print("title: — нет в локализации ENG и общей (возможно, во внешнем файле)")
        if ds:
            print(f"desc: {cut(strip_loc(ds.text), args.desc)}")
        if d.kind == "focus":
            pre = " & ".join("|".join(g) for g in d.extra["prereq"])  # type: ignore[union-attr]
            kids = [x.name for x in ix.defs if x.kind == "focus" and any(d.name in g for g in x.extra["prereq"])]  # type: ignore[union-attr]
            more = f" (+{len(kids) - 12})" if len(kids) > 12 else ""
            print(f"<- prereq: {pre or '—'} | excl: {','.join(d.extra['excl']) or '—'} | -> children: {', '.join(kids[:12]) or '—'}{more}")  # type: ignore[arg-type]
            print(f"icon: {d.extra['icon']}  (иконки фокусов определены вне этого checkout — локально не проверяются)")
        elif d.kind == "event":
            e = d.extra
            print(f"{d.group}; picture={e['picture'] or '—'}; triggered_only={e['triggered_only'] or 'нет'}")
            for k, txt in event_options(ix, d)[:8]:
                print(f"  opt {k}: {cut(txt, 70)}")
        elif d.kind == "idea":
            pic = str(d.extra.get("picture") or "")
            if pic:
                sp = ix.sprite_for(pic, ("GFX_idea_", "GFX_", ""))
                print(f"picture: {pic}" + (f" -> {sp[0]} @ {sp[1]}:{sp[2]}" if sp else " (спрайт не найден локально)"))
        out = outgoing(ix, d)
        for k in ("event", "idea", "decision", "focus", "effect", "gui", "sloc", "dynmod", "modifier", "trait", "opinion", "autonomy"):
            if k in out and not (d.kind == "focus" and k == "focus"):
                label = {"event": "fires/uses events", "idea": "ideas", "decision": "decisions"}.get(k, k)
                more = f" (+{len(out[k]) - 10})" if len(out[k]) > 10 else ""
                print(f"{label}: {', '.join(ref_desc(ix, n, k) for n in out[k][:10])}{more}")
        fl = flags_of(ix, d)
        if fl:
            print("flags: " + "; ".join(f"{k} {','.join(v[:8])}" + (f"(+{len(v) - 8})" if len(v) > 8 else "") for k, v in fl.items()))
        if not args.no_incoming:
            inc, outside = incoming(ix, d)
            for k, names in inc.items():
                more = f" (+{len(names) - 10})" if len(names) > 10 else ""
                print(f"used-by {k}: {', '.join(ref_desc(ix, n, k) for n in names[:10])}{more}")
            if outside:
                print(f"used-by вне определений ENG: {short_hits(outside)}")
            if not inc and not outside:
                tail = " — никто не вызывает (проверьте on_actions и эффекты вне ENG: refs)" if d.kind == "event" else ""
                print(f"used-by: —{tail}")
        print()
    return 0


def cmd_branch(ix: Index, args: argparse.Namespace) -> int:
    """Досье ветки фокусов: события, идеи, решения, эффекты и строки локализации, на которые она ссылается."""
    infos = [i for i in ix.fileinfo("focus") if i.exists]
    if not infos:
        print("файл дерева фокусов не найден (alias focus)", file=sys.stderr)
        return 2
    info = infos[0]
    needle = " ".join(args.name)
    secs = [s for s in match_sections(info, needle) if any(d.kind == "focus" and d.section == s[0] for d in info.defs)]
    if not secs:
        print(f"ветка «{needle}» не найдена; список: ls focus", file=sys.stderr)
        return 1
    primary = next((i.path for i in ix.files if i.spec.kind == "loc"), "")
    for name, a, b in secs[: args.limit]:
        focuses = [d for d in info.defs if d.kind == "focus" and d.section == name]
        agg: Dict[str, Dict[str, int]] = {}
        loc_lines: Dict[str, List[int]] = {"focus": [], "ideas": [], "events": []}
        other_sections: Dict[str, int] = {}
        own = {d.name for d in focuses}
        for f in focuses:
            for k, names in outgoing(ix, f).items():
                bucket = agg.setdefault(k, {})
                for n in names:
                    bucket[n] = bucket.get(n, 0) + 1
            for e in (ix.title_of(f), ix.desc_of(f)):
                if e and e.path == primary:
                    loc_lines["focus"].append(e.line)
        print(f"## ветка «{name}»: фокусы {a}-{b}, {len(focuses)} шт., вход {focuses[0].name}")
        for n in agg.get("focus", {}):
            if n not in own:
                for x in ix.lookup(n, "focus"):
                    other_sections[x.section] = other_sections.get(x.section, 0) + 1
        if other_sections:
            print("связи с другими ветками (prerequisite/проверки): " + ", ".join(f"{k}×{v}" for k, v in sorted(other_sections.items(), key=lambda kv: -kv[1])[:6]))
        evs = [x for n in agg.get("event", {}) for x in ix.lookup(n, "event")]
        if evs:
            by_ns: Dict[str, List[Def]] = {}
            for x in evs:
                by_ns.setdefault(x.name.split(".")[0], []).append(x)
            for ns, lst in sorted(by_ns.items(), key=lambda kv: -len(kv[1])):
                chains = []
                for x in sorted(lst, key=lambda d: d.start):
                    if x.section and x.section not in chains:
                        chains.append(x.section)
                total = sum(1 for x in ix.defs if x.kind == "event" and x.name.split(".")[0] == ns)
                tail = f" (всего в namespace {total}, остальные вызывают события/on_actions)" if total > len(lst) else ""
                print(f"events {ns} ×{len(lst)}{tail}: Britain.txt:{run_text(span_runs(lst))} цепочки: {cut('; '.join(chains), 90)}")
            for x in evs:
                for e in (ix.title_of(x), ix.desc_of(x)):
                    if e and e.path == primary:
                        loc_lines["events"].append(e.line)
                for key, _txt in event_options(ix, x):
                    for ent in ix.loc.get(key, []):
                        if ent.path == primary:
                            loc_lines["events"].append(ent.line)
        else:
            print("events: — (эта ветка событий не вызывает)")
        ideas = [x for n in agg.get("idea", {}) for x in ix.lookup(n, "idea")]
        if ideas:
            by_sec: Dict[str, List[Def]] = {}
            for x in ideas:
                by_sec.setdefault(x.section or x.group, []).append(x)
            ranked = sorted(by_sec.items(), key=lambda kv: -len(kv[1]))
            more = f"; +{len(ranked) - 5} секций" if len(ranked) > 5 else ""
            print("ideas (на которые ссылаются фокусы): " + "; ".join(
                f"{sec} ×{len(lst)} ({lst[0].path.rsplit('/', 1)[-1]}:{run_text(span_runs(lst, 120))})" for sec, lst in ranked[:5]) + more)
            for x in ideas:
                for e in (ix.title_of(x), ix.desc_of(x)):
                    if e and e.path == primary:
                        loc_lines["ideas"].append(e.line)
        for k in ("decision", "effect", "gui", "sloc", "dynmod", "modifier", "trait", "opinion", "autonomy"):
            if k in agg:
                top = sorted(agg[k].items(), key=lambda kv: (-kv[1], kv[0]))
                shown = ", ".join(f"{n}×{c}" if c > 1 else n for n, c in top[:8])
                print(f"{k}: {shown}" + (f" (+{len(top) - 8})" if len(top) > 8 else ""))
        parts = []
        for label, nums in loc_lines.items():
            if not nums:
                continue
            cl = runs(nums, 12)
            top = sorted(sorted(cl, key=lambda c: -c[2])[:4])
            parts.append(f"{label} {run_text(top)}" + (f" (+{len(cl) - 4} мелких)" if len(cl) > 4 else ""))
        if parts:
            print(f"loc ({primary.rsplit('/', 1)[-1]}): " + " | ".join(parts))
        print()
    if len(secs) > args.limit:
        print(f"… ещё {len(secs) - args.limit} веток; уточните название")
    return 0


def cmd_hooks(ix: Index, args: argparse.Namespace) -> int:
    """Файлы вне ENG-набора, которые ссылаются на ENG-определения: точки врезки в общие системы."""
    skip_kinds = {"onaction", "shortcut"}  # on_startup и т. п. — общие слова, не уникальные имена
    names = {n for n, lst in ix.by_name.items() if any(d.kind not in skip_kinds for d in lst)}
    owned = {i.path for i in ix.files if i.exists and not i.spec.prefixes}
    word = re.compile(rb"[A-Za-z_][\w.]*")
    found: Dict[str, Dict[str, List[int]]] = {}
    for path in iter_files(ix.root, SEARCH_SUFFIXES):
        rel = path.relative_to(ix.root / MD).as_posix()
        if rel in owned:
            continue
        data = path.read_bytes()
        starts: Optional[List[int]] = None
        for m in word.finditer(data):
            tok = m.group().rstrip(b".").decode("utf-8", "replace")
            if tok not in names:
                continue
            if starts is None:
                starts = [i for i, b in enumerate(data) if b == 10]
            line = bisect.bisect_left(starts, m.start()) + 1
            holder = ix.def_at(rel, line)
            if holder is not None and holder.name == tok and holder.start == line:
                continue  # это само определение ENG-идеи внутри общего файла, а не ссылка
            found.setdefault(rel, {}).setdefault(tok, []).append(line)
    if not found:
        print("ссылок на ENG-определения вне ENG-файлов не найдено")
        return 1
    print(f"hooks: {len(found)} файлов вне ENG-набора ссылаются на ENG-определения (ссылок | имён | типы)")
    for rel, toks in sorted(found.items(), key=lambda kv: -sum(len(v) for v in kv[1].values()))[: args.limit]:
        kinds: Dict[str, int] = {}
        for t in toks:
            k = ix.by_name[t][0].kind
            kinds[k] = kinds.get(k, 0) + 1
        total = sum(len(v) for v in toks.values())
        print(f"{total:5d} {len(toks):4d}  {rel}  " + " ".join(f"{k}:{n}" for k, n in sorted(kinds.items())))
        if args.names:
            sample = sorted(toks.items(), key=lambda kv: kv[1][0])[:12]
            print("       " + ", ".join(f"{t}@{v[0]}" for t, v in sample) + (f" (+{len(toks) - 12})" if len(toks) > 12 else ""))
    return 0


def cmd_lint(ix: Index, args: argparse.Namespace) -> int:
    """Повторяемые проверки британского контента (см. lint.py): находки с файлом, строкой и пояснением."""
    only = [g for g in (args.only or "").split(",") if g]
    bad = [g for g in only if g not in eng_lint.GROUPS]
    if bad:
        print(f"неизвестные группы: {', '.join(bad)}; доступны: {', '.join(eng_lint.GROUPS)}", file=sys.stderr)
        return 2
    findings = eng_lint.run(ix, only)
    by_check: Dict[str, List[eng_lint.Finding]] = {}
    for f in findings:
        by_check.setdefault(f.check, []).append(f)
    if not findings:
        print("lint ENG: находок нет (" + ", ".join(only or eng_lint.GROUPS) + ")")
        return 0
    print(f"lint ENG: {len(findings)} находок в {len(by_check)} проверках (статический анализ: подозрительно по тексту, не «сломано в игре»)")
    for check, items in sorted(by_check.items()):
        hint = eng_lint.HINTS.get(check)
        print(f"[{check}] {len(items)}" + (f"  ({hint})" if hint else ""))
        for f in items[: args.limit]:
            print(f"  {f.name}  {f.where}  {f.text}")
        if len(items) > args.limit:
            print(f"  … ещё {len(items) - args.limit}; --limit")
    return 1


def cmd_refs(ix: Index, args: argparse.Namespace) -> int:
    suffixes = SEARCH_SUFFIXES + ((".yml",) if args.loc else ())
    hits = search_token(ix.root, args.token, suffixes)
    if not hits:
        print(f"«{args.token}» не найден в {MD}/ (суффиксы: {', '.join(suffixes)})")
        return 1
    # строка определения — первое вхождение имени внутри блока определения ENG
    defn: Set[Tuple[str, int]] = set()
    for d in ix.lookup(args.token):
        inside = [h.line for h in hits if h.path == d.path and d.start <= h.line <= d.end]
        if inside:
            defn.add((d.path, min(inside)))
    grouped: Dict[str, List[int]] = {}
    for h in hits:
        grouped.setdefault(h.path, []).append(h.line)
    print(f"{args.token}: {len(hits)} вхождений в {len(grouped)} файлах  (* — определение ENG)")
    for path, nums in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0]))[: args.limit]:
        marks = [f"{n}*" if (path, n) in defn else str(n) for n in nums[:14]]
        more = f" +{len(nums) - 14}" if len(nums) > 14 else ""
        print(f"{path}: {','.join(marks)}{more} ({len(nums)})")
    if len(grouped) > args.limit:
        print(f"… ещё {len(grouped) - args.limit} файлов; --limit")
    return 0


def cmd_loc(ix: Index, args: argparse.Namespace) -> int:
    pattern = args.key
    entries = ix.loc if args.eng else ix.loc_all()
    if any(ch in pattern for ch in "*?"):
        keys = [k for k in entries if fnmatch.fnmatchcase(k, pattern)]
    else:
        keys = [pattern] if pattern in entries else [k for k in entries if k.lower() == pattern.lower()]
    shown = 0
    for k in sorted(keys, key=lambda k: (entries[k][0].path, entries[k][0].line)):
        for e in entries[k]:
            if shown >= args.limit:
                print(f"… обрезано на {args.limit}; поднимите --limit")
                return 0
            txt = e.text if args.full else cut(e.text, 300)
            print(f"{e.key}  {e.path.rsplit('/', 1)[-1]}:{e.line}  \"{txt}\"")
            shown += 1
    return 0 if shown else 1
