"""two_sum: array('q') + hash-slot prefilter (no false negatives), exact check only on survivors."""
from array import array
import numpy as np
from funcs import two_sum as _inc

_M = (1 << 16) - 1


def two_sum(nums, target):
    if type(target) is not int or type(nums) not in (list, tuple) or len(nums) < 2:
        return _inc(nums, target)
    if not set(map(type, nums)) <= {int, bool}:
        return _inc(nums, target)
    try:
        arr = np.frombuffer(array("q", nums), np.int64)
    except (TypeError, OverflowError):
        return _inc(nums, target)
    if not (abs(target) < 2 ** 62 and int(arr.min()) > -2 ** 62 and int(arr.max()) < 2 ** 62):
        return _inc(nums, target)
    c = target - arr
    tb = np.zeros(_M + 1, np.bool_)
    tb[arr & _M] = True
    maybe = np.flatnonzero(tb[c & _M])  # indices whose partner value may exist
    if maybe.size == 0:
        return None
    ok = np.isin(c[maybe], arr)
    cand = np.unique(arr[maybe[ok]]).tolist()
    if len(cand) > 64:
        return _inc(nums, target)
    best = None
    for v in cand:
        hit = np.flatnonzero(arr == v)
        if hit.size and (best is None or hit[0] < best[0]):
            i = int(hit[0])
            hit = np.flatnonzero(arr[i + 1:] == target - v)
            if hit.size:
                best = (i, i + 1 + int(hit[0]))
    return best
