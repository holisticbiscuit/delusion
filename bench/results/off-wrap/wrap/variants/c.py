"""Variant C: re.finditer token scanner with leftover check."""

import re

_TOKEN = re.compile(r'(\d*\.?\d+)(ms|[wdhms])', re.IGNORECASE)
_MULT = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}
_ORDER = list(_MULT.keys())


def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")

    stripped = s.strip()
    if not stripped:
        raise ValueError(f"invalid duration: {s!r}")

    tokens = list(_TOKEN.finditer(stripped))
    if not tokens:
        raise ValueError(f"invalid duration: {s!r}")

    covered = set()
    for m in tokens:
        covered.update(range(m.start(), m.end()))
    for i, ch in enumerate(stripped):
        if ch != ' ' and i not in covered:
            raise ValueError(f"invalid duration: {s!r}")

    for j in range(len(tokens) - 1):
        gap = stripped[tokens[j].end():tokens[j + 1].start()]
        if gap and not gap.isspace():
            raise ValueError(f"invalid duration: {s!r}")
        inside_num = stripped[tokens[j].end():tokens[j + 1].start()].replace(' ', '')
        if inside_num:
            raise ValueError(f"invalid duration: {s!r}")

    total = 0.0
    last_order = -1
    seen = set()
    for m in tokens:
        num_str, unit = m.group(1), m.group(2).lower()
        if unit in seen:
            raise ValueError(f"invalid duration: {s!r}")
        seen.add(unit)
        idx = _ORDER.index(unit)
        if idx <= last_order:
            raise ValueError(f"invalid duration: {s!r}")
        last_order = idx
        total += float(num_str) * _MULT[unit]

    return total
