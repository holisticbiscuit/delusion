"""moving_average: float-only fast path with no TwoSum scaffolding: one bound test, cumsum, subtract, divide, tolist.
Anything the bound rejects (large magnitudes, inf, nan) goes to the incumbent; int / Fraction keep the exact prefix route."""
from fractions import Fraction
from itertools import accumulate

import numpy as np

import funcs

_TWO51 = 2.0 ** -51


def moving_average(xs, k):
    n = len(xs)
    kinds = set(map(type, xs)) if 0 < k <= n else None
    if kinds == {float}:
        x = np.fromiter(xs, np.float64, n)
        if (n + k + 1) * max(x.max(), -x.min()) * _TWO51 <= 1e-10:  # nan fails this too
            c = np.empty(n + 1)
            c[0] = 0.0
            np.cumsum(x, out=c[1:])
            d = c[k:] - c[:-k]
            d /= k
            return d.tolist()
        return funcs.moving_average(xs, k)
    if kinds and (kinds <= {int, bool} or kinds == {Fraction}):
        pre = [0, *accumulate(xs)]
        return [(pre[i + k] - pre[i]) / k for i in range(n - k + 1)]
    return [sum(xs[i:i + k]) / k for i in range(n - k + 1)]
