"""Variant B: character-by-character state machine, no regex."""

_UNITS = ('w', 'd', 'h', 'm', 's', 'ms')
_MULT = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}


def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")

    i = 0
    n = len(s)
    total = 0.0
    last_unit_idx = -1
    found = False

    while i < n and s[i] == ' ':
        i += 1

    while i < n:
        if s[i] == ' ':
            while i < n and s[i] == ' ':
                i += 1
            continue

        start = i
        while i < n and (s[i].isdigit() or s[i] == '.'):
            i += 1
        if i == start:
            raise ValueError(f"invalid duration: {s!r}")
        num_str = s[start:i]
        if num_str.count('.') > 1 or num_str == '.':
            raise ValueError(f"invalid duration: {s!r}")

        if i < n and s[i] == ' ':
            raise ValueError(f"invalid duration: {s!r}")

        unit_start = i
        while i < n and s[i].isalpha():
            i += 1
        unit = s[unit_start:i].lower()
        if not unit:
            raise ValueError(f"invalid duration: {s!r}")

        if unit not in _MULT:
            raise ValueError(f"invalid duration: {s!r}")

        unit_idx = _UNITS.index(unit)
        if unit_idx <= last_unit_idx:
            raise ValueError(f"invalid duration: {s!r}")
        last_unit_idx = unit_idx

        total += float(num_str) * _MULT[unit]
        found = True

    if not found:
        raise ValueError(f"invalid duration: {s!r}")

    return total
