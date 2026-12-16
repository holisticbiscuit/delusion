"""dedupe: ints in a dense range -> first-occurrence scatter table in numpy; else dict.fromkeys."""
from array import array
from operator import itemgetter
import numpy as np
from funcs import dedupe as _inc


def dedupe(items):
    if type(items) not in (list, tuple) or len(items) < 64 or not set(map(type, items)) <= {int}:
        return _inc(items)
    try:
        a = np.frombuffer(array("q", items), np.int64)
    except OverflowError:
        return _inc(items)
    n = len(a)
    lo = int(a.min())
    span = int(a.max()) - lo + 1
    if span > 4 * n:
        return _inc(items)
    k = a - lo
    f = np.empty(span, np.int32)
    f[k[::-1]] = np.arange(n - 1, -1, -1, dtype=np.int32)  # repeated index: last write wins = first occurrence
    pos = np.flatnonzero(f[k] == np.arange(n, dtype=np.int32))
    return list(itemgetter(*pos.tolist())(items)) if pos.size > 1 else [items[0]]
