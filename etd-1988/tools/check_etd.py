#!/usr/bin/env python3
"""Статическая проверка модуля ETD (без запуска игры).

    python etd-1988/tools/check_etd.py                 # из корня репозитория
    python check_etd.py --root путь/к/каталогу/модуля

Проверяет: баланс скобок; параметры эпохи; набор контейнеров trigger_year_YYYY_events;
планируемые события (id существует, days и random_days в пределах года, is_triggered_only = yes);
ключи локализации (english и russian, BOM); закладки; END_DATE.
Код возврата: 0 - ошибок нет, 1 - есть ошибки. Предупреждения на код возврата не влияют.
"""
import argparse
import re
import sys
from pathlib import Path


def strip_comments(text):
    """Убирает комментарии (#...) вне кавычек."""
    out = []
    for line in text.split('\n'):
        in_q, cut = False, len(line)
        for i, ch in enumerate(line):
            if ch == '"':
                in_q = not in_q
            elif ch == '#' and not in_q:
                cut = i
                break
        out.append(line[:cut])
    return '\n'.join(out)


def read(path):
    return strip_comments(path.read_text(encoding='utf-8-sig', errors='replace'))


def brace_balance_ok(text):
    depth = 0
    in_q = False
    for ch in text:
        if ch == '"':
            in_q = not in_q
        elif not in_q and ch == '{':
            depth += 1
        elif not in_q and ch == '}':
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def block_after(text, start):
    """Текст внутри первой пары скобок после позиции start (или None)."""
    i = text.find('{', start)
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(text):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
        j += 1
    return None


def loc_keys(path):
    keys = set()
    for line in path.read_text(encoding='utf-8-sig', errors='replace').split('\n'):
        m = re.match(r'^\s*([\w.\-]+):\d*\s+"', line)
        if m:
            keys.add(m.group(1))
    return keys


def check(root):
    errors, warnings, info = [], [], []
    txts = sorted(p for p in root.rglob('*.txt') if 'tools' not in p.parts)

    for p in txts:
        if not brace_balance_ok(read(p)):
            errors.append(f'{p.relative_to(root)}: нарушен баланс скобок')

    # --- параметры эпохи
    core_files = sorted((root / 'common/scripted_effects').glob('*etd_core*.txt'))
    if not core_files:
        errors.append('не найден common/scripted_effects/*etd_core*.txt')
        return errors, warnings, info
    core = read(core_files[0])
    m1 = re.search(r'global\.etd_first_year\s*=\s*(\d{4})', core)
    m2 = re.search(r'global\.etd_horizon\s*=\s*(\d{4})', core)
    if not (m1 and m2):
        errors.append('в etd_startup не заданы global.etd_first_year и global.etd_horizon')
        return errors, warnings, info
    first, horizon = int(m1.group(1)), int(m2.group(1))
    if first > horizon:
        errors.append(f'первый год {first} позже горизонта {horizon}')
    if 'meta_effect' not in core or 'trigger_year_[year]_events' not in core:
        errors.append('диспетчер etd_dispatch_year: нет meta_effect с trigger_year_[year]_events')
    hooks = ''.join(read(p) for p in (root / 'common/on_actions').glob('*.txt'))
    for hook in ('on_startup', 'on_monthly'):
        if hook not in hooks:
            errors.append(f'в on_actions нет хука {hook}')

    # --- контейнеры лет
    containers, dups = {}, []
    for p in sorted((root / 'common/scripted_effects').glob('*.txt')):
        text = read(p)
        for m in re.finditer(r'^trigger_year_(\d{4})_events\s*=\s*\{', text, re.M):
            y = int(m.group(1))
            if y in containers:
                dups.append(y)
            containers[y] = block_after(text, m.start()) or ''
    for y in dups:
        errors.append(f'контейнер trigger_year_{y}_events определён больше одного раза')
    want = set(range(first, horizon + 1))
    miss, extra = sorted(want - set(containers)), sorted(set(containers) - want)
    if miss:
        errors.append(f'нет контейнеров для лет: {miss}')
    if extra:
        errors.append(f'контейнеры вне диапазона {first}-{horizon}: {extra}')
    info.append(f'параметры: первый год {first}, горизонт {horizon}; контейнеров {len(containers)}')

    # --- события: определения
    events = {}
    for p in sorted((root / 'events').glob('*.txt')):
        text = read(p)
        for m in re.finditer(r'^country_event\s*=\s*\{', text, re.M):
            body = block_after(text, m.start()) or ''
            mid = re.search(r'\bid\s*=\s*([\w.]+)', body)
            if mid:
                events[mid.group(1)] = body
    for eid, body in events.items():
        if not re.search(r'is_triggered_only\s*=\s*yes', body):
            errors.append(f'событие {eid}: нет is_triggered_only = yes')

    # --- планируемые из контейнеров
    sched = 0
    for y, body in sorted(containers.items()):
        for m in re.finditer(r'country_event\s*=\s*\{([^{}]*)\}', body):
            args = m.group(1)
            mid = re.search(r'\bid\s*=\s*([\w.]+)', args)
            if not mid:
                errors.append(f'контейнер {y}: country_event без id')
                continue
            sched += 1
            if mid.group(1) not in events:
                errors.append(f'контейнер {y}: событие {mid.group(1)} не найдено в events/')
            days = re.search(r'\bdays\s*=\s*(\d+)', args)
            rnd = re.search(r'random_days\s*=\s*(\d+)', args)
            d = int(days.group(1)) if days else 0
            r = int(rnd.group(1)) if rnd else 0
            if d > 365:
                errors.append(f'контейнер {y}: {mid.group(1)}: days = {d} больше 365')
            elif d + r > 365:
                warnings.append(f'контейнер {y}: {mid.group(1)}: days + random_days = {d + r} выходит за год')
    info.append(f'событий в проекте: {len(events)}; планируется из контейнеров: {sched}')

    # --- локализация
    loc = {}
    for lang in ('english', 'russian'):
        keys = set()
        for p in sorted((root / 'localisation' / lang).glob('*.yml')):
            if not p.read_bytes().startswith(b'\xef\xbb\xbf'):
                errors.append(f'{p.relative_to(root)}: нет BOM (UTF-8 с BOM обязателен)')
            if not re.match(rf'\s*l_{lang}:', p.read_text(encoding='utf-8-sig').split('\n')[0]):
                errors.append(f'{p.relative_to(root)}: первая строка должна быть l_{lang}:')
            keys |= loc_keys(p)
        loc[lang] = keys
    need = set()
    for body in events.values():
        for k in ('title', 'desc'):
            for m in re.finditer(rf'\b{k}\s*=\s*([\w.]+)', body):
                need.add(m.group(1))
        for m in re.finditer(r'\bname\s*=\s*([\w.]+)', body):
            need.add(m.group(1))

    # --- закладки
    for p in sorted((root / 'common/bookmarks').glob('*.txt')):
        text = read(p)
        for m in re.finditer(r'^\tbookmark\s*=\s*\{', text, re.M):
            body = block_after(text, m.start()) or ''
            for k in ('name', 'desc'):
                mk = re.search(rf'\b{k}\s*=\s*"([^"]+)"', body)
                if mk:
                    need.add(mk.group(1))
            need.update(re.findall(r'\bhistory\s*=\s*"([^"]+)"', body))
            md = re.search(r'\bdate\s*=\s*(\d+)\.(\d+)\.(\d+)\.(\d+)', body)
            if not md:
                errors.append(f'{p.name}: у закладки нет даты вида Г.М.Д.Ч')
            elif not first <= int(md.group(1)) <= horizon:
                warnings.append(f'{p.name}: год закладки {md.group(1)} вне диапазона {first}-{horizon}')
            if 'randomize_weather' not in body:
                errors.append(f'{p.name}: в закладке нет effect с randomize_weather (обязателен)')
    for lang, keys in loc.items():
        for k in sorted(need - keys):
            errors.append(f'нет ключа локализации {k} ({lang})')

    # --- defines
    for p in sorted((root / 'common/defines').glob('*.lua')):
        me = re.search(r'END_DATE\s*=\s*"(\d+)\.', p.read_text(encoding='utf-8-sig'))
        if me and int(me.group(1)) <= horizon:
            errors.append(f'{p.name}: END_DATE ({me.group(1)}) не позже горизонта {horizon}')
    return errors, warnings, info


def main():
    ap = argparse.ArgumentParser(description='Статическая проверка модуля ETD')
    ap.add_argument('--root', default=None, help='каталог модуля (по умолчанию etd-1988 рядом с tools/)')
    args = ap.parse_args()
    root = Path(args.root) if args.root else Path(__file__).resolve().parent.parent
    errors, warnings, info = check(root)
    for line in info:
        print('инфо:', line)
    for line in warnings:
        print('предупреждение:', line)
    for line in errors:
        print('ОШИБКА:', line)
    print(f'итог: ошибок {len(errors)}, предупреждений {len(warnings)}')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
