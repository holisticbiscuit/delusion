"""flatten: two-pass, count leaves with one scan per level, then one extend-per-sublist into a presized list via islice-free slice assign."""
from functools import reduce
from operator import iadd


def flatten(nested):
    level = nested if type(nested) is list else list(nested)
    kinds = set(map(type, level))
    depth = 0
    while kinds == {list} and depth < 1000:
        if len(level) > 32:
            out = [None] * sum(map(len, level))
            i = 0
            for s in level:
                j = i + len(s)
                out[i:j] = s
                i = j
            level = out
        else:
            level = reduce(iadd, level, [])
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
