"""Variant C: findall tokenizer + ordered validation."""
import re

_TOKEN = re.compile(r'(\d*\.?\d+)([a-zA-Z]+)')
_UNIT_ORDER = ['w', 'd', 'h', 'm', 's', 'ms']
_MULTIPLIERS = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")

    stripped = s.strip()
    if not stripped:
        raise ValueError(f"invalid duration: {s!r}")

    # tokenize: extract all number+unit pairs
    tokens = _TOKEN.findall(stripped)
    if not tokens:
        raise ValueError(f"invalid duration: {s!r}")

    # rebuild what the tokens cover and compare to stripped (minus whitespace between parts)
    rebuilt = ''.join(num + unit for num, unit in tokens)
    # the original minus allowed inter-part whitespace should equal rebuilt
    # allowed whitespace: only between parts (after a unit, before a digit)
    compressed = re.sub(r'(?<=[a-zA-Z])\s+(?=[\d.])', '', stripped)
    if compressed != rebuilt:
        raise ValueError(f"invalid duration: {s!r}")

    # validate units: known, no repeats, correct order
    total = 0.0
    last_idx = -1
    for num_str, unit_str in tokens:
        unit_lower = unit_str.lower()
        if unit_lower not in _MULTIPLIERS:
            raise ValueError(f"unknown unit: {unit_str!r}")
        idx = _UNIT_ORDER.index(unit_lower)
        if idx <= last_idx:
            raise ValueError(f"invalid duration: {s!r}")
        last_idx = idx
        if num_str == '.':
            raise ValueError(f"invalid duration: {s!r}")
        total += float(num_str) * _MULTIPLIERS[unit_lower]

    return total
