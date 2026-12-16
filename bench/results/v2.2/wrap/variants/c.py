"""Variant C: functional pipeline — tokenize, validate, accumulate."""
import re
from functools import reduce

_MULT = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}
_RANK = {u: i for i, u in enumerate(_MULT)}
_TOKENIZE = re.compile(r'(\d*\.?\d+)(w|d|h|ms|m|s)', re.IGNORECASE)


def _extract(s):
    t = s.strip()
    if not t:
        raise ValueError("empty duration string")
    tokens = [(m.group(1), m.group(2).lower(), m.start(), m.end()) for m in _TOKENIZE.finditer(t)]
    if not tokens:
        raise ValueError(f"invalid: {s!r}")
    if tokens[0][2] != 0 or tokens[-1][3] != len(t):
        raise ValueError(f"stray chars: {s!r}")
    for a, b in zip(tokens, tokens[1:]):
        gap = t[a[3]:b[2]]
        if gap and not gap.isspace():
            raise ValueError(f"stray chars: {s!r}")
    return [(num, unit) for num, unit, _, _ in tokens]


def _validate(pairs):
    last = -1
    for _, unit in pairs:
        r = _RANK[unit]
        if r <= last:
            raise ValueError(f"repeated or out-of-order: {unit}")
        last = r
    return pairs


def _accumulate(pairs):
    return reduce(lambda acc, p: acc + float(p[0]) * _MULT[p[1]], pairs, 0.0)


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")
    return _accumulate(_validate(_extract(s)))
