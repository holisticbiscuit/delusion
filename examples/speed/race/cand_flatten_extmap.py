"""flatten: gather by list.extend mapped over the level, driven by a zero-length deque."""
from collections import deque


def flatten(nested):
    level = nested if type(nested) is list else list(nested)
    kinds = set(map(type, level))
    depth = 0
    while kinds == {list} and depth < 1000:
        out = []
        deque(map(out.extend, level), maxlen=0)
        level = out
        kinds = set(map(type, level))
        depth += 1
    if not any(issubclass(k, list) for k in kinds):
        return level if level is not nested else list(level)
    out = []
    _flat(level, out)
    return out


def _flat(seq, out):
    for x in seq:
        if isinstance(x, list):
            _flat(x, out)
        else:
            out.append(x)
