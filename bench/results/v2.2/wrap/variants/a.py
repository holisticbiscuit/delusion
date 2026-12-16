"""Variant A: single full-string regex with named groups — most concise."""
import re

_FULL = re.compile(
    r'^\s*'
    r'(?:(?P<w>\d*\.?\d+)[wW]\s*)?'
    r'(?:(?P<d>\d*\.?\d+)[dD]\s*)?'
    r'(?:(?P<h>\d*\.?\d+)[hH]\s*)?'
    r'(?:(?P<min>\d*\.?\d+)[mM](?![sS])\s*)?'
    r'(?:(?P<s>\d*\.?\d+)[sS]\s*)?'
    r'(?:(?P<ms>\d*\.?\d+)[mM][sS]\s*)?'
    r'$'
)
_MULT = {'w': 604800, 'd': 86400, 'h': 3600, 'min': 60, 's': 1, 'ms': 0.001}


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")
    m = _FULL.match(s)
    if not m or not any(m.group(k) for k in _MULT):
        raise ValueError(f"invalid duration: {s!r}")
    total = 0.0
    for k, mult in _MULT.items():
        v = m.group(k)
        if v is not None:
            if v == '' or v == '.':
                raise ValueError(f"invalid number for unit {k}: {s!r}")
            total += float(v) * mult
    return total
