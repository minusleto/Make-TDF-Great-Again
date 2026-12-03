"""Проверки британского контента: то, что аудитор проекта не видит, и то, что дёшево перепроверить.

Каждая проверка принимает Index и возвращает список находок. Это статический анализ текста:
находка означает «подозрительно по тексту», а не «сломано в игре»; спорные случаи помечены.
"""
from __future__ import annotations

import bisect
import re
from typing import Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

from eng_nav_lib.core import (
    CTX_KIND,
    EVENT_KEYS,
    MD,
    SEARCH_SUFFIXES,
    Block,
    Def,
    Index,
    focus_positions,
    iter_files,
    iter_refs,
    read_lines,
    scan,
    strip_loc,
)

PREFIXES = ("ENG_", "britain_", "british_", "eng_")
BRITISH_TAGS = ("ENG", "SCO", "WAS", "NIR", "IRE")
GROUPS = ("focus", "events", "refs", "sloc", "assets", "tags", "loc")
WORD_RE = re.compile(rb"[A-Za-z_][\w.]*")
BRACKET_RE = re.compile(r"\[([A-Za-z_]\w*)\]")
TAG_RE = re.compile(r'\s*([A-Z0-9]{3})\s*=\s*"([^"]*)"')


HINTS = {
    "event-unreachable": "все события is_triggered_only: без вызывающего событие не сработает; ответ мог быть задуман для события другой страны",
    "sprite-missing": "спрайты могут быть определены в файлах, которых нет в checkout (иконки фокусов вообще не проверяются)",
    "sloc-key-as-call": "в [ ] вызывается scripted loc (она сама подставляет ключ), а не имя ключа локализации",
    "sloc-undefined": "у идей есть тексты ключа *_loc1, но самой scripted loc нет: тултип не покажет эффекты",
    "loc-duplicate-differs": "какой из двух текстов использует игра, проверяется только в игре",
    "tag-path": "остальные теги в common/country_tags указывают путь с расширением .txt; влияние на загрузку проверять в игре",
}


class Finding(NamedTuple):
    check: str
    name: str
    where: str
    text: str


def _short(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _where(d: Def) -> str:
    return f"{_short(d.path)}:{d.span}"


def _primary_loc(ix: Index) -> str:
    return next((i.path for i in ix.files if i.spec.kind == "loc" and i.exists), "")


# ───────────────────────────── фокусы ─────────────────────────────

def _prereq_cycles(focuses: Dict[str, Def]) -> List[List[str]]:
    graph = {n: [m for g in d.extra["prereq"] for m in g if m in focuses] for n, d in focuses.items()}  # type: ignore[union-attr]
    state: Dict[str, int] = {}
    cycles: List[List[str]] = []
    for start in graph:
        if start in state:
            continue
        state[start] = 1
        path = [start]
        stack = [iter(graph[start])]
        while stack:
            nxt = next(stack[-1], None)
            if nxt is None:
                state[path.pop()] = 2
                stack.pop()
            elif state.get(nxt) == 1:
                cycles.append(path[path.index(nxt):] + [nxt])
            elif nxt not in state:
                state[nxt] = 1
                path.append(nxt)
                stack.append(iter(graph[nxt]))
    return cycles


def check_focus(ix: Index) -> List[Finding]:
    out: List[Finding] = []
    focuses = {d.name: d for d in ix.defs if d.kind == "focus"}
    pos = focus_positions(ix)
    for name, d in focuses.items():
        if pos.get(name) is None:
            out.append(Finding("focus-position", name, _where(d), "координаты не вычисляются (цикл или нет якоря relative_position_id)"))
        rel = str(d.extra.get("relpos") or "")
        if rel and rel not in focuses:
            out.append(Finding("focus-undefined-ref", name, _where(d), f"relative_position_id = {rel}: такого фокуса нет"))
        for group in d.extra["prereq"]:  # type: ignore[union-attr]
            for ref in group:
                if ref not in focuses:
                    out.append(Finding("focus-undefined-ref", name, _where(d), f"prerequisite {ref}: такого фокуса нет"))
        for ref in d.extra["excl"]:  # type: ignore[union-attr]
            if ref not in focuses:
                out.append(Finding("focus-undefined-ref", name, _where(d), f"mutually_exclusive {ref}: такого фокуса нет"))
            elif name not in focuses[ref].extra["excl"]:  # type: ignore[operator]
                out.append(Finding("focus-exclusive-asymmetry", name, _where(d), f"исключает {ref}, но {ref} не исключает его в ответ"))
        if not ix.title_of(d):
            out.append(Finding("focus-no-title", name, _where(d), "нет названия в loc (игрок увидит ID)"))
    by_xy: Dict[Tuple[int, int], List[str]] = {}
    for name, xy in pos.items():
        if xy:
            by_xy.setdefault(xy, []).append(name)
    for xy, names in sorted(by_xy.items()):
        if len(names) > 1:
            out.append(Finding("focus-collision", names[0], _where(focuses[names[0]]), f"одна клетка {xy}: {', '.join(names)}"))
    for cyc in _prereq_cycles(focuses):
        out.append(Finding("focus-prereq-cycle", cyc[0], _where(focuses[cyc[0]]), "цикл prerequisite: " + " -> ".join(cyc)))
    return out


# ───────────────────────────── события ─────────────────────────────

def scan_words(ix: Index, names: Set[str]) -> Dict[str, List[Tuple[str, int]]]:
    """Вхождения слов из `names` во всех скриптах мода за один проход: имя -> [(файл, строка)]."""
    hits: Dict[str, List[Tuple[str, int]]] = {}
    for path in iter_files(ix.root, SEARCH_SUFFIXES):
        rel = path.relative_to(ix.root / MD).as_posix()
        data = path.read_bytes()
        starts: Optional[List[int]] = None
        for m in WORD_RE.finditer(data):
            tok = m.group().rstrip(b".").decode("utf-8", "replace")
            if tok not in names:
                continue
            if starts is None:
                starts = [i for i, b in enumerate(data) if b == 10]
            hits.setdefault(tok, []).append((rel, bisect.bisect_left(starts, m.start()) + 1))
    return hits


def _unreachable_events(ix: Index, events: Dict[str, Def], words: Dict[str, List[Tuple[str, int]]]) -> Tuple[Set[str], Dict[str, Set[str]]]:
    edges: Dict[str, Set[str]] = {n: set() for n in events}
    reach: Set[str] = set()
    for name, d in events.items():
        for rel, ln in words.get(name, []):
            if rel == d.path and d.start <= ln <= d.end:
                continue
            holder = ix.def_at(rel, ln)
            if holder is not None and holder.kind == "event":
                edges[holder.name].add(name)
            else:
                reach.add(name)
    todo = list(reach)
    while todo:
        for nxt in edges[todo.pop()]:
            if nxt not in reach:
                reach.add(nxt)
                todo.append(nxt)
    return set(events) - reach, edges


def check_events(ix: Index, words: Dict[str, List[Tuple[str, int]]]) -> List[Finding]:
    out: List[Finding] = []
    events = {d.name: d for d in ix.defs if d.kind == "event"}
    dead, edges = _unreachable_events(ix, events, words)
    for name in sorted(dead, key=lambda n: events[n].start):
        d = events[name]
        callers = sorted(u for u, tgt in edges.items() if name in tgt)
        note = f"вызывается только из недостижимых: {', '.join(callers)}" if callers else "никто не вызывает"
        out.append(Finding("event-unreachable", name, _where(d), note))
    info = next((i for i in ix.files if i.spec.alias == "events" and i.exists), None)
    if info is None:
        return out
    blocks, _ = scan(read_lines(ix.root / MD / info.path))
    options: Dict[int, List[Block]] = {}
    for b in blocks:
        if b.key == "option" and b.parent >= 0 and b.sc and "name" in b.sc:
            options.setdefault(b.parent, []).append(b)
    start_idx = {b.start: i for i, b in enumerate(blocks) if b.depth == 0}
    for name, d in events.items():
        if str(d.extra.get("hidden", "")) == "yes":
            continue  # скрытые события не показываются: локализация не нужна
        for field in ("title", "desc"):
            key = str(d.extra.get(field) or "")
            if key and not ix.loc_text(key):
                out.append(Finding("event-no-loc", name, _where(d), f"{field} = {key}: нет в локализации"))
        for opt in options.get(start_idx.get(d.start, -1), []):
            label = str(opt.sc["name"]) if opt.sc else ""
            if label and not ix.loc_text(label):
                out.append(Finding("event-option-no-loc", name, f"{_short(d.path)}:{opt.start}", f"опция {label}: нет в локализации"))
    return out


# ───────────────────────────── висячие ссылки ─────────────────────────────

def _global_defs(ix: Index) -> Dict[str, Set[str]]:
    """Имена идей, решений, событий и фокусов во всём моде (читаем только файлы, где есть ENG-префиксы)."""
    base = ix.root / MD
    result: Dict[str, Set[str]] = {"idea": set(), "decision": set(), "event": set(), "focus": set()}
    needles = tuple(p.encode() for p in PREFIXES)
    for sub, kind in (("common/ideas", "idea"), ("common/decisions", "decision"), ("events", "event"), ("common/national_focus", "focus")):
        folder = base / sub
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.txt")):
            if not any(n in path.read_bytes() for n in needles):
                continue
            blocks, _ = scan(read_lines(path))
            for b in blocks:
                if kind == "idea" and b.depth == 2 and b.key:
                    result[kind].add(b.key)
                elif kind == "decision" and b.depth <= 1 and b.key:
                    result[kind].add(b.key)
                elif kind == "event" and b.depth == 0 and b.key in EVENT_KEYS and b.sc and "id" in b.sc:
                    result[kind].add(b.sc["id"])
                elif kind == "focus" and b.depth == 1 and b.key == "focus" and b.sc and "id" in b.sc:
                    result[kind].add(b.sc["id"])
    return result


def check_refs(ix: Index) -> List[Finding]:
    """Ссылки из ENG-файлов на несуществующие ENG-фокусы, идеи, события и решения (по ключу контекста)."""
    out: List[Finding] = []
    defs = _global_defs(ix)
    seen: Set[Tuple[str, str, int]] = set()
    for info in ix.files:
        if not info.exists or info.spec.kind == "loc":
            continue
        lines = read_lines(ix.root / MD / info.path)
        for tok, key, ln in iter_refs(lines, 1, len(lines)):
            kind = CTX_KIND.get(key)
            if kind in defs and tok.startswith(PREFIXES) and tok not in defs[kind] and (info.path, tok, ln) not in seen:
                seen.add((info.path, tok, ln))
                out.append(Finding("dangling-ref", tok, f"{_short(info.path)}:{ln}", f"{key} = {tok}: {kind} с таким ID нигде не определён"))
    return out


# ───────────────────────────── scripted localisation ─────────────────────────────

def _all_scripted_loc(ix: Index, own: Set[str]) -> Set[str]:
    names = set(own)
    folder = ix.root / MD / "common" / "scripted_localisation"
    if folder.is_dir():
        for path in sorted(folder.glob("*.txt")):
            blocks, _ = scan(read_lines(path))
            names |= {b.sc["name"] for b in blocks if b.depth == 0 and b.key == "defined_text" and b.sc and "name" in b.sc}
    return names


def check_sloc(ix: Index, words: Dict[str, List[Tuple[str, int]]]) -> List[Finding]:
    out: List[Finding] = []
    primary = _primary_loc(ix)
    own = {d.name: d for d in ix.defs if d.kind == "sloc"}
    defined = _all_scripted_loc(ix, set(own))
    called: Set[str] = set()
    for key, entries in ix.loc.items():
        for e in entries:
            if e.path != primary:
                continue
            for m in BRACKET_RE.finditer(e.text):
                name = m.group(1)
                called.add(name)
                if not name.startswith(PREFIXES) or name in defined:
                    continue
                if name in ix.loc:
                    out.append(Finding("sloc-key-as-call", name, f"{_short(e.path)}:{e.line}",
                                       f"[{name}] в {key}: ключ loc вместо scripted loc"))
                else:
                    out.append(Finding("sloc-undefined", name, f"{_short(e.path)}:{e.line}", f"[{name}] в {key}: scripted loc не определена"))
    candidates = {}
    for name, d in own.items():
        uses = [h for h in words.get(name, []) if not (h[0] == d.path and d.start <= h[1] <= d.end)]
        if name not in called and not uses:
            candidates[name] = d
    if candidates:
        pattern = re.compile(r"\[(" + "|".join(re.escape(n) for n in candidates) + r")\]")
        for entries in ix.loc_all().values():
            for e in entries:
                for m in pattern.finditer(e.text):
                    candidates.pop(m.group(1), None)
    for name, d in sorted(candidates.items(), key=lambda kv: kv[1].start):
        out.append(Finding("sloc-unused", name, _where(d), "определена, но не вызывается"))
    return out


# ───────────────────────────── ассеты, теги, локализация ─────────────────────────────

def check_assets(ix: Index) -> List[Finding]:
    out: List[Finding] = []
    for d in ix.defs:
        pic = str(d.extra.get("picture") or "")
        if not pic:
            continue
        if d.kind == "event" and pic not in ix.sprites:
            out.append(Finding("sprite-missing", d.name, _where(d), f"picture = {pic}: нет спрайта"))
        elif d.kind == "idea" and not ix.sprite_for(pic, ("GFX_idea_", "GFX_", "")):
            out.append(Finding("sprite-missing", d.name, _where(d), f"picture = {pic}: нет GFX_idea_{pic}"))
    return out


def check_tags(ix: Index) -> List[Finding]:
    out: List[Finding] = []
    folder = ix.root / MD / "common" / "country_tags"
    if not folder.is_dir():
        return out
    for path in sorted(folder.glob("*.txt")):
        for ln, line in enumerate(read_lines(path), 1):
            m = TAG_RE.match(line)
            if m and m.group(1) in BRITISH_TAGS and not m.group(2).endswith(".txt"):
                out.append(Finding("tag-path", m.group(1), f"{path.name}:{ln}", f'путь "{m.group(2)}" без .txt'))
    return out


def check_loc(ix: Index) -> List[Finding]:
    out: List[Finding] = []
    primary = _primary_loc(ix)
    for key, entries in sorted(ix.loc.items()):
        here = [e for e in entries if e.path == primary]
        if len(here) > 1 and len({e.text for e in here}) > 1:
            texts = " | ".join(f'L{e.line} "{strip_loc(e.text)[:40]}"' for e in here)
            out.append(Finding("loc-duplicate-differs", key, _short(primary), f"ключ определён {len(here)} раза с разным текстом: {texts}"))
    return out


# ───────────────────────────── запуск ─────────────────────────────

def run(ix: Index, only: Sequence[str]) -> List[Finding]:
    chosen = list(only) if only else list(GROUPS)
    words: Dict[str, List[Tuple[str, int]]] = {}
    if {"events", "sloc"} & set(chosen):
        words = scan_words(ix, {d.name for d in ix.defs if d.kind in ("event", "sloc")})
    out: List[Finding] = []
    for group in chosen:
        if group == "focus":
            out += check_focus(ix)
        elif group == "events":
            out += check_events(ix, words)
        elif group == "refs":
            out += check_refs(ix)
        elif group == "sloc":
            out += check_sloc(ix, words)
        elif group == "assets":
            out += check_assets(ix)
        elif group == "tags":
            out += check_tags(ix)
        elif group == "loc":
            out += check_loc(ix)
    return out
