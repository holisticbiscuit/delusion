"""two_sum: array('q') conversion (rejects floats/overflow itself) + strict type guard + intersect1d."""
from array import array
import numpy as np
from funcs import two_sum as _inc

STRICT = True


def two_sum(nums, target):
    if type(target) is not int or type(nums) not in (list, tuple) or len(nums) < 2:
        return _inc(nums, target)
    if STRICT and not set(map(type, nums)) <= {int, bool}:
        return _inc(nums, target)
    try:
        arr = np.frombuffer(array("q", nums), np.int64)
    except (TypeError, OverflowError):
        return _inc(nums, target)
    if not (abs(target) < 2 ** 62 and int(arr.min()) > -2 ** 62 and int(arr.max()) < 2 ** 62):
        return _inc(nums, target)
    cand = np.intersect1d(arr, target - arr, assume_unique=True).tolist()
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
