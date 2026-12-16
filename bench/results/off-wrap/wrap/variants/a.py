"""Variant A: single full-string regex with order enforcement via capture groups."""

import re

_PATTERN = re.compile(
    r'^\s*'
    r'(?:(\d*\.?\d+)(w)\s*)?'
    r'(?:(\d*\.?\d+)(d)\s*)?'
    r'(?:(\d*\.?\d+)(h)\s*)?'
    r'(?:(\d*\.?\d+)(m(?!s))\s*)?'
    r'(?:(\d*\.?\d+)(s)\s*)?'
    r'(?:(\d*\.?\d+)(ms)\s*)?'
    r'$',
    re.IGNORECASE,
)

_MULTIPLIERS = {
    'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001,
}


def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")

    m = _PATTERN.match(s)
    if m is None or all(g is None for g in m.groups()):
        raise ValueError(f"invalid duration: {s!r}")

    groups = m.groups()
    total = 0.0
    found_any = False
    for i in range(0, len(groups), 2):
        num, unit = groups[i], groups[i + 1]
        if num is not None:
            found_any = True
            total += float(num) * _MULTIPLIERS[unit.lower()]

    if not found_any:
        raise ValueError(f"invalid duration: {s!r}")

    return total
