"""Variant B: manual char-by-char scanner — no regex, no imports."""

_UNITS = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}
_ORDER = ('w', 'd', 'h', 'm', 's', 'ms')


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")
    t = s.strip()
    if not t:
        raise ValueError("empty duration string")
    i, n = 0, len(t)
    total = 0.0
    last_order = -1
    found_any = False
    while i < n:
        if found_any:
            while i < n and t[i] in ' \t':
                i += 1
            if i >= n:
                break
        num_start = i
        has_dot = False
        while i < n and (t[i].isdigit() or (t[i] == '.' and not has_dot)):
            if t[i] == '.':
                has_dot = True
            i += 1
        if i == num_start:
            raise ValueError(f"expected number at position {num_start}: {s!r}")
        num_str = t[num_start:i]
        if num_str == '.':
            raise ValueError(f"invalid number at position {num_start}: {s!r}")
        if i >= n:
            raise ValueError(f"number without unit: {s!r}")
        if i + 1 < n and t[i:i+2].lower() == 'ms':
            unit = 'ms'
            i += 2
        elif t[i].lower() in ('w', 'd', 'h', 'm', 's'):
            unit = t[i].lower()
            i += 1
        else:
            raise ValueError(f"unknown unit at position {i}: {s!r}")
        order = _ORDER.index(unit)
        if order <= last_order:
            raise ValueError(f"repeated or out-of-order unit: {unit}")
        last_order = order
        total += float(num_str) * _UNITS[unit]
        found_any = True
    if not found_any:
        raise ValueError(f"no duration parts found: {s!r}")
    return total
