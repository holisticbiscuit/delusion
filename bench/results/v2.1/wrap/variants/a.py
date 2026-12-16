"""Variant A: single-regex parser."""
import re

_PATTERN = re.compile(
    r'^\s*'
    r'(?:(\d*\.?\d+)(w)\s*)?'
    r'(?:(\d*\.?\d+)(d)\s*)?'
    r'(?:(\d*\.?\d+)(h)\s*)?'
    r'(?:(\d*\.?\d+)(m)(?!s)\s*)?'
    r'(?:(\d*\.?\d+)(s)\s*)?'
    r'(?:(\d*\.?\d+)(ms)\s*)?'
    r'$',
    re.IGNORECASE,
)

_MULTIPLIERS = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")
    m = _PATTERN.match(s)
    if not m:
        raise ValueError(f"invalid duration: {s!r}")
    total = 0.0
    found = False
    for i in range(0, 12, 2):
        num, unit = m.group(i + 1), m.group(i + 2)
        if num is not None:
            total += float(num) * _MULTIPLIERS[unit.lower()]
            found = True
    if not found:
        raise ValueError(f"invalid duration: {s!r}")
    return total
