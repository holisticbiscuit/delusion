"""Variant B: hand-written state-machine parser, no regex."""

_UNITS = [
    ('w', 604800), ('d', 86400), ('h', 3600),
    ('m', 60), ('s', 1), ('ms', 0.001),
]


def parse_duration(s):
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")

    i = 0
    n = len(s)
    total = 0.0
    found_any = False
    unit_idx = 0  # tracks order: next valid unit must be at or after this index

    # skip leading whitespace
    while i < n and s[i] == ' ':
        i += 1

    while i < n:
        # skip inter-part whitespace
        if s[i] == ' ':
            while i < n and s[i] == ' ':
                i += 1
            if i >= n:
                break
            # after whitespace we must see a digit or dot (start of next part)

        # parse number: digits with optional dot
        start = i
        has_dot = False
        while i < n and (s[i].isdigit() or (s[i] == '.' and not has_dot)):
            if s[i] == '.':
                has_dot = True
            i += 1

        if i == start:
            # no number found — stray character
            raise ValueError(f"invalid duration: {s!r}")

        num_str = s[start:i]
        if num_str == '.':
            raise ValueError(f"invalid duration: {s!r}")

        num = float(num_str)

        # check for whitespace inside part (between number and unit)
        if i < n and s[i] == ' ':
            # peek ahead: is the rest just whitespace? then number without unit
            rest = s[i:].strip()
            if rest == '':
                raise ValueError(f"invalid duration: {s!r}")
            raise ValueError(f"invalid duration: {s!r}")

        # parse unit
        matched_unit = False
        for idx in range(unit_idx, len(_UNITS)):
            uname, umult = _UNITS[idx]
            if s[i:i+len(uname)].lower() == uname:
                # 'm' must not match 'ms' — if unit is 'm', check next char isn't 's'
                if uname == 'm' and i + 1 < n and s[i+1:i+2].lower() == 's':
                    continue
                total += num * umult
                i += len(uname)
                unit_idx = idx + 1
                matched_unit = True
                found_any = True
                break

        if not matched_unit:
            raise ValueError(f"invalid duration: {s!r}")

    if not found_any:
        raise ValueError(f"invalid duration: {s!r}")

    # skip trailing whitespace already consumed by loop
    return total
