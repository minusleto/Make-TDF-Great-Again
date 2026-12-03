"""Ядро eng_nav: чтение файлов, сканер блоков HOI-скриптов, реестр определений ENG, локализация, поиск токена."""
from __future__ import annotations

import bisect
import os
import re
from pathlib import Path
from typing import Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple

MD = "mdredux"
TOKEN_BYTES = 3.5  # грубая оценка: байтов на токен для HOI-скриптов и yml

EVENT_KEYS = frozenset(("country_event", "news_event", "state_event", "unit_leader_event", "operative_leader_event"))
# Какие ключи (слева от «=») задают смысл ссылки: нужно, когда одно имя встречается у разных сущностей.
CTX_KIND = {
    "focus": "focus", "has_completed_focus": "focus", "complete_national_focus": "focus",
    "unlock_national_focus": "focus", "relative_position_id": "focus", "prerequisite": "focus",
    "mutually_exclusive": "focus",
    "add_ideas": "idea", "remove_ideas": "idea", "has_idea": "idea", "idea": "idea", "add_idea": "idea",
    "remove_idea": "idea", "swap_ideas": "idea", "add_timed_idea": "idea", "modify_timed_idea": "idea",
    "country_event": "event", "news_event": "event", "state_event": "event", "unit_leader_event": "event",
    "activate_decision": "decision", "activate_targeted_decision": "decision", "has_decision": "decision",
    "remove_decision": "decision", "unlock_decision_tooltip": "decision", "decision": "decision",
    "remove_targeted_decision": "decision", "activate_mission": "decision", "remove_mission": "decision",
    "has_active_mission": "decision", "set_country_flag": "flag", "has_country_flag": "flag",
}
# Скалярные поля, которые сканер запоминает у прямого родителя (первое вхождение).
CAPTURE = frozenset((
    "id", "name", "icon", "x", "y", "relative_position_id", "cost", "title", "desc", "picture",
    "target", "is_triggered_only", "fire_only_once", "hidden",
))
LIST_PARENTS = frozenset(("prerequisite", "mutually_exclusive"))
FLAG_RE = re.compile(r"\b(set|clr|has|modify)_(?:country|global)_flag\s*=\s*(?:\{[^{}]*?\bflag\s*=\s*)?\"?([\w.@:\-]+)")
TOKEN_RE = re.compile(r'"(?:\\.|[^"\\])*"|#|[{}=]|[^\s{}="#]+')
LOC_RE = re.compile(r'^[ \t]+([^\s:#]+):\d*[ \t]+"((?:\\.|[^"\\\n])*)"', re.M)
SPRITE_RE = re.compile(r'name\s*=\s*"([^"]+)"')
COLOR_RE = re.compile(r"§.")
HEADER3_RE = re.compile(r"^\s*#{3,}\s*(.*?)\s*#*\s*$")
HEADER0_RE = re.compile(r"^#+\s*(\S.*?)\s*#*\s*$")
HEADERLOC_RE = re.compile(r"^\s*#+\s*(\S.*?)\s*#*\s*$")


class Spec(NamedTuple):
    alias: str
    path: str  # от корня репозитория
    kind: str
    role: str
    depth: int = 0  # глубина блоков-определений (0 — верхний уровень)
    prefixes: Tuple[str, ...] = ()  # для общих файлов: брать только ключи с этими префиксами


SPECS: Tuple[Spec, ...] = (
    Spec("focus", f"{MD}/common/national_focus/United Kingdom_Focus_Tree.txt", "focus",
         "дерево фокусов ENG: партийные ветки, монархия, Brexit, армия, экономика, внешняя политика, Green", 1),
    Spec("events", f"{MD}/events/Britain.txt", "event", "события ENG, namespace britain_*"),
    Spec("ideas", f"{MD}/common/ideas/Britain_ideas.txt", "idea", "идеи и нацдухи ENG: country + hidden_ideas", 2),
    Spec("decisions", f"{MD}/common/decisions/United Kingdom.txt", "decision", "категории и решения ENG (внешка, юнионизм, экономика, политика)", 1),
    Spec("dec_cats", f"{MD}/common/decisions/categories/united_kingdom_decision_categories.txt", "category", "категории решений: иконка, приоритет, scripted GUI"),
    Spec("effects", f"{MD}/common/scripted_effects/99_ENG_scripted_effects..txt", "effect", "юнионизм и парламент: scripted effects (в имени файла две точки — так в репозитории)"),
    Spec("leaders", f"{MD}/common/scripted_effects/ENG_political_leaders.txt", "effect", "set_leader_ENG: смена лидеров и партий"),
    Spec("sgui", f"{MD}/common/scripted_guis/ENG_scripted_gui.txt", "gui", "scripted GUI: юнионизм, парламент, выбор билля", 1),
    Spec("sloc", f"{MD}/common/scripted_localisation/ENG_scripted_localisation.txt", "sloc", "scripted loc: уровни юнионизма и национализма"),
    Spec("sloc", f"{MD}/common/scripted_localisation/99_ENG_scripted_localisation.txt", "sloc", "scripted loc: динамические тексты идей (ENG_<идея>_loc), билли, иконки поддержки, деволюция"),
    Spec("onact", f"{MD}/common/on_actions/99_ENG_on_actions.txt", "onaction", "on_actions ENG: старт и ежемесячные эффекты", 1),
    Spec("dynmod", f"{MD}/common/dynamic_modifiers/09_britain_dynamic_modifiers.txt", "dynmod", "динамические модификаторы (NHS, деволюция, Лондон…)"),
    Spec("moddef", f"{MD}/common/modifier_definitions/ENG_modifier_definitions.txt", "modifier", "определения модификаторов: поддержка Lords/Commons/Backbenchers, юнионизм"),
    Spec("traits", f"{MD}/common/country_leader/ENG_traits.txt", "trait", "трейты лидеров ENG", 1),
    Spec("opinion", f"{MD}/common/opinion_modifiers/United_Kingdom.txt", "opinion", "opinion modifiers ENG", 1),
    Spec("mio", f"{MD}/common/military_industrial_organization/organizations/MD_ENG_organizations.txt", "mio", "MIO ENG (BAE, QinetiQ, Thales, AgustaWestland)"),
    Spec("autonomy", f"{MD}/common/autonomous_states/MDC_britain_autonomies.txt", "autonomy", "уровень автономии «Subject of Kingdom»"),
    Spec("faction", f"{MD}/common/factions/templates/99_ENG.txt", "faction", "шаблон фракции CANZUK"),
    Spec("hist", f"{MD}/common/history/countries/ENG - United Kingdom.txt", "file", "стартовая история ENG: один блок 2000.1.1"),
    Spec("hist_sco", f"{MD}/common/history/countries/SCO - Scotland.txt", "file", "история SCO"),
    Spec("hist_was", f"{MD}/common/history/countries/WAS - Wales.txt", "file", "история WAS"),
    Spec("hist_nir", f"{MD}/common/history/countries/NIR - Northern Ireland.txt", "file", "история NIR"),
    Spec("gfx", f"{MD}/interface/british_parlament.gfx", "file", "спрайты парламента"),
    Spec("gui", f"{MD}/interface/eng_scripted_gui.gui", "file", "GUI юнионизма"),
    Spec("gui", f"{MD}/interface/MDC_ENG_parlament.gui", "file", "GUI парламента"),
    Spec("loc", f"{MD}/localisation/english/MD_focus_ENG_l_english.yml", "loc", "вся ENG-локализация: фокусы, события, идеи, решения, подсказки"),
)
# Общие файлы идей: ENG-идеи лежат в них компактными кластерами.
SHARED_IDEA_FILES: Tuple[Spec, ...] = tuple(
    Spec("ideas", f"{MD}/common/ideas/{name}.txt", "idea", role, 2, ("ENG_", "eng_"))
    for name, role in (
        ("AA_Companies", "компании ENG"), ("AA_Branches", "ветки/категории ENG"),
        ("AA_laws_structures", "законы и госструктуры ENG"), ("AA_laws_economic_special", "экономические особые идеи"),
    )
)
# Общая локализация: берём только ключи с ENG-префиксами.
SHARED_LOC_FILES: Tuple[str, ...] = (
    "equipment_l_english.yml", "MD_techs_l_english.yml", "MDC_companies_localisation_l_english.yml",
    "MDC_departments_localisation_l_english.yml", "tank_modules_l_english.yml", "countries_l_english.yml",
    "traits_l_english.yml", "MD_ideas_l_english.yml", "MD_subideology_parties_l_english.yml",
)
LOC_DIR = f"{MD}/localisation/english"
EVENT_SUBKEY_RE = re.compile(r"^(.+?\.\d+)\.\w+$")
ENG_KEY_RE = re.compile(r"^(ENG_|eng_|britain_|british_|SCO_|WAS_|NIR_)")
EXTERNAL_DIRS = (MD,)
SEARCH_SUFFIXES = (".txt", ".gui", ".gfx")


# ───────────────────────────── чтение файлов ─────────────────────────────

_LINES_CACHE: Dict[Path, List[str]] = {}


def read_lines(path: Path) -> List[str]:
    """Строки файла без BOM и «\\r»; кодировка терпимая (в мод попадают не-UTF-8 файлы)."""
    cached = _LINES_CACHE.get(path)
    if cached is None:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
        cached = [line.rstrip("\r") for line in text.split("\n")]
        _LINES_CACHE[path] = cached
    return cached


def strip_loc(text: str) -> str:
    """Текст локализации без цветовых кодов и с видимыми переводами строк."""
    return COLOR_RE.sub("", text).replace("\\n", " ⏎ ")


def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


# ───────────────────────────── сканер блоков ─────────────────────────────

class Block:
    """Блок `key = { … }`: границы, глубина, родитель и ключевые скаляры прямых детей."""

    __slots__ = ("key", "start", "end", "depth", "parent", "sc", "vals")

    def __init__(self, key: str, start: int, depth: int, parent: int) -> None:
        self.key = key
        self.start = start
        self.end = 0
        self.depth = depth
        self.parent = parent
        self.sc: Optional[Dict[str, str]] = None
        self.vals: Optional[List[str]] = None


def scan(lines: Sequence[str]) -> Tuple[List[Block], int]:
    """Один проход по тексту: все блоки с границами. Возвращает (блоки, число нарушений баланса скобок).

    Комментарии `#` и строки в кавычках учитываются; ключ блока — слово перед `= {`.
    """
    blocks: List[Block] = []
    stack: List[int] = []
    prev = prev2 = ""
    unbalanced = 0
    for ln, line in enumerate(lines, 1):
        for m in TOKEN_RE.finditer(line):
            tok = m.group()
            c = tok[0]
            if c == "#":
                break
            if c == "{":
                blocks.append(Block(prev2 if prev == "=" else "", ln, len(stack), stack[-1] if stack else -1))
                stack.append(len(blocks) - 1)
            elif c == "}":
                if stack:
                    blocks[stack.pop()].end = ln
                else:
                    unbalanced += 1
            elif c != "=" and prev == "=" and stack:
                if prev2 in CAPTURE:
                    cur = blocks[stack[-1]]
                    if cur.sc is None:
                        cur.sc = {}
                    cur.sc.setdefault(prev2, tok.strip('"'))
                elif prev2 == "focus" and blocks[stack[-1]].key in LIST_PARENTS:
                    cur = blocks[stack[-1]]
                    if cur.vals is None:
                        cur.vals = []
                    cur.vals.append(tok)
            prev2, prev = prev, tok
    for idx in stack:
        blocks[idx].end = len(lines)
        unbalanced += 1
    return blocks, unbalanced


def iter_refs(lines: Sequence[str], start: int, end: int) -> Iterator[Tuple[str, str, int]]:
    """Токены-значения в диапазоне строк с ключом контекста: (токен, ключ, строка).

    Ключ — слово слева от «=»; для `id = X` — ключ охватывающего блока (country_event и т. п.);
    для голых значений в списках (`add_ideas = { a b }`) — ключ охватывающего блока.
    """
    stack: List[str] = []
    prev = prev2 = ""
    for ln in range(start, end + 1):
        for m in TOKEN_RE.finditer(lines[ln - 1]):
            tok = m.group()
            c = tok[0]
            if c == "#":
                break
            if c == "{":
                stack.append(prev2 if prev == "=" else "")
            elif c == "}":
                if stack:
                    stack.pop()
            elif c != "=" and tok[0] != '"':
                if prev == "=":
                    key = stack[-1] if prev2 == "id" and stack else prev2
                    yield tok, key, ln
                elif prev != "=" and stack:
                    yield tok, stack[-1], ln
            prev2, prev = prev, tok


# ───────────────────────────── реестр определений ─────────────────────────────

class Def:
    """Именованное определение (фокус, событие, идея, решение, эффект…) с границами в файле."""

    __slots__ = ("kind", "name", "path", "start", "end", "section", "group", "extra")

    def __init__(self, kind: str, name: str, path: str, start: int, end: int, section: str = "",
                 group: str = "", extra: Optional[Dict[str, object]] = None) -> None:
        self.kind = kind
        self.name = name
        self.path = path
        self.start = start
        self.end = end
        self.section = section
        self.group = group
        self.extra = extra or {}

    @property
    def span(self) -> str:
        return f"{self.start}-{self.end}"


class FileInfo:
    __slots__ = ("spec", "path", "lines", "size", "defs", "headers", "unbalanced", "exists")

    def __init__(self, spec: Spec, path: str, exists: bool) -> None:
        self.spec = spec
        self.path = path
        self.exists = exists
        self.lines = 0
        self.size = 0
        self.defs: List[Def] = []
        self.headers: List[Tuple[int, str]] = []
        self.unbalanced = 0


def find_headers(lines: Sequence[str], kind: str) -> List[Tuple[int, str]]:
    """Заголовки секций из комментариев: формат зависит от типа файла."""
    regex = {"event": HEADER0_RE, "loc": HEADERLOC_RE}.get(kind, HEADER3_RE)
    out: List[Tuple[int, str]] = []
    for ln, line in enumerate(lines, 1):
        if "#" not in line:
            continue
        if kind == "event" and not line.startswith("#"):
            continue
        if kind == "loc" and not line.lstrip().startswith("#"):
            continue
        m = regex.match(line)
        if not m:
            continue
        text = m.group(1).strip("# \t")
        if not text or any(ch in text for ch in "={}"):
            continue  # закомментированный код, а не заголовок
        out.append((ln, text))
    return out


def header_at(headers: Sequence[Tuple[int, str]], line: int) -> Tuple[int, str]:
    """Ближайший заголовок секции выше строки: (строка заголовка, название) или (0, "")."""
    idx = bisect.bisect_left([h[0] for h in headers], line) - 1
    return headers[idx] if idx >= 0 else (0, "")


def section_at(headers: Sequence[Tuple[int, str]], line: int) -> str:
    return header_at(headers, line)[1]


def extract_defs(spec: Spec, rel: str, lines: Sequence[str], blocks: Sequence[Block], headers: Sequence[Tuple[int, str]]) -> List[Def]:
    """Определения файла по правилам его типа."""
    out: List[Def] = []
    kind = spec.kind
    for idx, blk in enumerate(blocks):
        sc = blk.sc or {}
        if kind == "focus":
            if blk.depth != 1:
                continue
            if blk.key == "focus" and "id" in sc:
                prereq: List[List[str]] = []
                excl: List[str] = []
                for child in blocks[idx + 1:]:
                    if child.start > blk.end:
                        break
                    if child.parent == idx and child.vals:
                        if child.key == "prerequisite":
                            prereq.append(child.vals)
                        elif child.key == "mutually_exclusive":
                            excl.extend(child.vals)
                out.append(Def("focus", sc["id"], rel, blk.start, blk.end, section_at(headers, blk.start), "",
                               {"icon": sc.get("icon", ""), "x": sc.get("x"), "y": sc.get("y"),
                                "relpos": sc.get("relative_position_id", ""), "cost": sc.get("cost", ""),
                                "prereq": prereq, "excl": excl}))
            elif blk.key == "shortcut" and "name" in sc:
                out.append(Def("shortcut", sc["name"], rel, blk.start, blk.end, "", "", {"target": sc.get("target", "")}))
        elif kind == "event":
            if blk.depth == 0 and blk.key in EVENT_KEYS and "id" in sc:
                out.append(Def("event", sc["id"], rel, blk.start, blk.end, section_at(headers, blk.start), blk.key,
                               {"title": sc.get("title", ""), "desc": sc.get("desc", ""), "picture": sc.get("picture", ""),
                                "triggered_only": sc.get("is_triggered_only", ""), "hidden": sc.get("hidden", "")}))
        elif kind == "idea":
            if blk.depth == spec.depth and blk.key and (not spec.prefixes or blk.key.startswith(spec.prefixes)):
                group = blocks[blk.parent].key if blk.parent >= 0 else ""
                head_line, label = header_at(headers, blk.start)
                if blk.parent >= 0 and head_line <= blocks[blk.parent].start:
                    label = ""  # заголовок относится к предыдущей группе
                section = f"{group}:{label}" if label else group
                if spec.prefixes:
                    section = Path(rel).stem
                out.append(Def("idea", blk.key, rel, blk.start, blk.end, section, group,
                               {"picture": sc.get("picture", ""), "name": sc.get("name", "")}))
        elif kind == "decision":
            if blk.depth == 0 and blk.key:
                out.append(Def("category", blk.key, rel, blk.start, blk.end))
            elif blk.depth == 1 and blk.key and blocks[blk.parent].depth == 0:
                out.append(Def("decision", blk.key, rel, blk.start, blk.end, blocks[blk.parent].key, blocks[blk.parent].key))
        elif kind == "sloc":
            if blk.depth == 0 and blk.key == "defined_text" and "name" in sc:
                out.append(Def("sloc", sc["name"], rel, blk.start, blk.end))
        elif kind == "autonomy":
            if blk.depth == 0 and "id" in sc:
                out.append(Def("autonomy", sc["id"], rel, blk.start, blk.end))
        elif kind != "file" and kind != "loc":
            if blk.depth == spec.depth and blk.key:
                out.append(Def(kind, blk.key, rel, blk.start, blk.end))
    return out


class LocEntry(NamedTuple):
    key: str
    text: str
    path: str
    line: int


def parse_loc(path: Path, rel: str, only_eng: bool = False) -> Iterator[LocEntry]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace").replace("\r", "")
    starts = [m.start() for m in re.finditer("\n", text)]
    for m in LOC_RE.finditer(text):
        key = m.group(1)
        if only_eng and not ENG_KEY_RE.match(key):
            continue
        yield LocEntry(key, m.group(2), rel, bisect.bisect_left(starts, m.start()) + 1)


class Index:
    """Реестр определений британского контента + локализация (лениво)."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: List[FileInfo] = []
        self.defs: List[Def] = []
        self.by_name: Dict[str, List[Def]] = {}
        self.by_file: Dict[str, List[Def]] = {}
        self._loc: Optional[Dict[str, List[LocEntry]]] = None
        self._loc_all = False
        self._sprites: Optional[Dict[str, Tuple[str, int]]] = None
        self.build()

    def build(self) -> None:
        for spec in SPECS + SHARED_IDEA_FILES:
            path = self.root / spec.path
            rel = spec.path[len(MD) + 1:] if spec.path.startswith(MD + "/") else spec.path
            info = FileInfo(spec, rel, path.is_file())
            self.files.append(info)
            if not info.exists:
                continue
            lines = read_lines(path)
            info.lines = len(lines) - (1 if lines and lines[-1] == "" else 0)
            info.size = path.stat().st_size
            if spec.kind == "loc":
                info.headers = find_headers(lines, "loc")
                continue
            if spec.kind == "file":
                continue
            blocks, info.unbalanced = scan(lines)
            info.headers = find_headers(lines, spec.kind if spec.kind in ("event", "idea", "focus") else "x")
            info.defs = extract_defs(spec, rel, lines, blocks, info.headers)
            self.defs.extend(info.defs)
        for d in self.defs:
            self.by_name.setdefault(d.name, []).append(d)
            self.by_file.setdefault(d.path, []).append(d)
        for lst in self.by_file.values():
            lst.sort(key=lambda d: (d.start, -d.end))

    # ── локализация ──
    @property
    def loc(self) -> Dict[str, List[LocEntry]]:
        if self._loc is None:
            self._loc = {}
            for info in self.files:
                if info.spec.kind == "loc" and info.exists:
                    for e in parse_loc(self.root / info.spec.path, info.path):
                        self._loc.setdefault(e.key, []).append(e)
        return self._loc

    def loc_all(self) -> Dict[str, List[LocEntry]]:
        """Вся английская локализация мода (для `loc` и общих файлов); читается один раз."""
        if not self._loc_all:
            loc = self.loc
            base = self.root / LOC_DIR
            if base.is_dir():
                for p in sorted(base.glob("*.yml")):
                    rel = f"{LOC_DIR[len(MD) + 1:]}/{p.name}"
                    if rel == next((i.path for i in self.files if i.spec.kind == "loc"), ""):
                        continue
                    for e in parse_loc(p, rel):
                        loc.setdefault(e.key, []).append(e)
            self._loc_all = True
        return self._loc

    def loc_text(self, key: str) -> Optional[LocEntry]:
        if not key:
            return None
        hit = self.loc.get(key)
        if not hit and not self._loc_all:
            hit = self.loc_all().get(key)
        return hit[0] if hit else None

    def title_of(self, d: Def) -> Optional[LocEntry]:
        if d.kind == "event":
            return self.loc_text(str(d.extra.get("title", "")))
        if d.kind == "idea":
            return self.loc_text(str(d.extra.get("name") or d.name))
        if d.kind in ("focus", "decision", "category", "dynmod", "modifier", "trait", "shortcut", "autonomy"):
            return self.loc_text(d.name)
        return None

    def desc_of(self, d: Def) -> Optional[LocEntry]:
        if d.kind == "event":
            return self.loc_text(str(d.extra.get("desc", "")))
        if d.kind in ("focus", "decision", "category", "idea", "trait"):
            return self.loc_text(f"{d.extra.get('name') or d.name}_desc")
        return None

    # ── спрайты ──
    @property
    def sprites(self) -> Dict[str, Tuple[str, int]]:
        if self._sprites is None:
            self._sprites = {}
            base = self.root / MD / "interface"
            if base.is_dir():
                for p in sorted(base.glob("*.gfx")):
                    rel = f"interface/{p.name}"
                    for ln, line in enumerate(read_lines(p), 1):
                        m = SPRITE_RE.search(line)
                        if m:
                            self._sprites.setdefault(m.group(1), (rel, ln))
        return self._sprites

    def sprite_for(self, base: str, prefixes: Sequence[str]) -> Optional[Tuple[str, str, int]]:
        for pre in prefixes:
            hit = self.sprites.get(pre + base)
            if hit:
                return pre + base, hit[0], hit[1]
        return None

    # ── поиск определений ──
    def lookup(self, name: str, kind: str = "") -> List[Def]:
        found = self.by_name.get(name, [])
        return [d for d in found if not kind or d.kind == kind]

    def def_at(self, path: str, line: int) -> Optional[Def]:
        lst = self.by_file.get(path)
        if not lst:
            return None
        pos = bisect.bisect_right([d.start for d in lst], line) - 1
        while pos >= 0:
            if lst[pos].end >= line:
                return lst[pos]
            pos -= 1
        return None

    def text_of(self, d: Def) -> List[str]:
        return read_lines(self.root / MD / d.path)[d.start - 1: d.end]

    def fileinfo(self, alias: str) -> List[FileInfo]:
        return [i for i in self.files if i.spec.alias == alias]


# ───────────────────────────── поиск токена по репозиторию ─────────────────────────────

class Hit(NamedTuple):
    path: str
    line: int


def token_regex(token: str) -> "re.Pattern[bytes]":
    return re.compile(rb"(?<![\w.])" + re.escape(token.encode("utf-8")) + rb"(?!\w|\.\w)")


def iter_files(root: Path, suffixes: Sequence[str]) -> Iterator[Path]:
    base = root / MD
    for dirpath, _dirs, names in os.walk(base):
        for n in sorted(names):
            if n.endswith(tuple(suffixes)):
                yield Path(dirpath) / n


def search_token(root: Path, token: str, suffixes: Sequence[str] = SEARCH_SUFFIXES) -> List[Hit]:
    """Вхождения токена как целого слова во всём `mdredux/` (быстрый поиск по байтам)."""
    pat = token_regex(token)
    hits: List[Hit] = []
    for path in iter_files(root, suffixes):
        data = path.read_bytes()
        if token.encode("utf-8") not in data:
            continue
        rel = path.relative_to(root / MD).as_posix()
        starts: Optional[List[int]] = None
        for m in pat.finditer(data):
            if starts is None:
                starts = [i for i, b in enumerate(data) if b == 10]
            hits.append(Hit(rel, bisect.bisect_left(starts, m.start()) + 1))
    return hits


def focus_positions(ix: Index) -> Dict[str, Optional[Tuple[int, int]]]:
    """Абсолютные координаты фокусов с учётом цепочек relative_position_id (None — не удалось разрешить)."""
    focuses = {d.name: d for d in ix.defs if d.kind == "focus"}
    memo: Dict[str, Optional[Tuple[int, int]]] = {}

    def resolve(name: str, depth: int = 0) -> Optional[Tuple[int, int]]:
        if name in memo:
            return memo[name]
        d = focuses.get(name)
        if d is None or depth > 200:
            return None
        try:
            x, y = int(str(d.extra["x"])), int(str(d.extra["y"]))
        except (TypeError, ValueError):
            memo[name] = None
            return None
        rel = str(d.extra.get("relpos") or "")
        memo[name] = None  # защита от циклов
        if rel:
            base = resolve(rel, depth + 1)
            memo[name] = (base[0] + x, base[1] + y) if base else None
        else:
            memo[name] = (x, y)
        return memo[name]

    for n in focuses:
        resolve(n)
    return memo
