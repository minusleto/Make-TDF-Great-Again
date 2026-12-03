"""Разбор аргументов и точка входа eng_nav."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from eng_nav_lib.core import Index, MD
from eng_nav_lib.commands import (
    cmd_branch,
    cmd_ctx,
    cmd_find,
    cmd_hooks,
    cmd_loc,
    cmd_lint,
    cmd_ls,
    cmd_map,
    cmd_refs,
    cmd_show,
)

def default_root() -> Path:
    here = Path(__file__).resolve()
    for cand in (here.parents[4] if len(here.parents) > 4 else None, Path.cwd()):
        if cand and (cand / MD).is_dir():
            return cand
    return Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="eng_nav", description="Навигатор по британскому (ENG) контенту TDF/MDC")
    ap.add_argument("--root", type=Path, default=None, help="корень репозитория (по умолчанию определяется сам)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("map", help="карта британских файлов").set_defaults(fn=cmd_map)
    p = sub.add_parser("ls", help="секции/определения файла по alias (см. map)")
    p.add_argument("alias")
    p.add_argument("section", nargs="*", help="часть названия секции, namespace или ID")
    p.add_argument("--limit", type=int, default=120)
    p.set_defaults(fn=cmd_ls)
    p = sub.add_parser("find", help="поиск по ID, названиям и описаниям")
    p.add_argument("words", nargs="+")
    p.add_argument("-k", "--kind", default="", help="focus|event|idea|decision|category|effect|gui|sloc|…")
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("show", help="блок определения по ID")
    p.add_argument("id")
    p.add_argument("-k", "--kind", default="")
    p.add_argument("--max-lines", type=int, default=150)
    p.add_argument("--all", action="store_true", help="блок целиком")
    p.add_argument("-n", "--numbers", action="store_true", help="с номерами строк")
    p.add_argument("--no-loc", action="store_true")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("ctx", help="досье по ID: место, текст, связи")
    p.add_argument("id")
    p.add_argument("-k", "--kind", default="")
    p.add_argument("--desc", type=int, default=240, help="длина описания в знаках")
    p.add_argument("--no-incoming", action="store_true", help="не искать входящие ссылки (быстрее)")
    p.set_defaults(fn=cmd_ctx)
    p = sub.add_parser("branch", help="досье ветки фокусов: события, идеи, решения, строки локализации")
    p.add_argument("name", nargs="+", help="часть названия ветки (см. ls focus)")
    p.add_argument("--limit", type=int, default=3, help="сколько совпавших веток показать")
    p.set_defaults(fn=cmd_branch)
    p = sub.add_parser("lint", help="проверки: фокусы, события, ссылки, scripted loc, спрайты, теги, дубли loc")
    p.add_argument("--only", default="", help="группы через запятую: focus,events,refs,sloc,assets,tags,loc")
    p.add_argument("--limit", type=int, default=10, help="строк на проверку")
    p.set_defaults(fn=cmd_lint)
    p = sub.add_parser("hooks", help="файлы вне ENG, ссылающиеся на ENG-определения (точки врезки)")
    p.add_argument("--names", action="store_true", help="показать имена и первые строки")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(fn=cmd_hooks)
    p = sub.add_parser("refs", help="все вхождения токена по файлам")
    p.add_argument("token")
    p.add_argument("--loc", action="store_true", help="искать и в локализации (.yml)")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(fn=cmd_refs)
    p = sub.add_parser("loc", help="записи локализации по ключу (* — шаблон)")
    p.add_argument("key")
    p.add_argument("--eng", action="store_true", help="только основной ENG-файл")
    p.add_argument("--full", action="store_true", help="текст целиком")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(fn=cmd_loc)
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    root = (args.root or default_root()).resolve()
    if not (root / MD).is_dir():
        print(f"каталог {MD}/ не найден в {root}; запускайте из корня репозитория или укажите --root", file=sys.stderr)
        return 2
    return args.fn(Index(root), args)
