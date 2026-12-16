"""flatten: same level-at-a-time route, but each level is copied into a preallocated list (no realloc growth)."""
from collections import deque
from functools import reduce
from itertools import accumulate, repeat
from operator import iadd


def _fill(level):
    lens = list(map(len, level))
    out = [None] * sum(lens)
    ends = accumulate(lens)
    starts = accumulate(lens, initial=0)
    deque(map(out.__setitem__, map(slice, starts, ends), level), maxlen=0)
    return out


def flatten(nested):
    level = nested if type(nested) is list else list(nested)
    kinds = set(map(type, level))
    depth = 0
    while kinds == {list} and depth < 1000:
        level = _fill(level) if len(level) > 32 else reduce(iadd, level, [])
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
