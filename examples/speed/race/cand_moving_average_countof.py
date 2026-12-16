"""moving_average: exact lean path; the all-float test is operator.countOf(map(type, xs), float) == n (no set build)."""
from operator import countOf

import numpy as np

import funcs

_TWO51 = 2.0 ** -51


def moving_average(xs, k):
    n = len(xs)
    if 0 < k <= n and countOf(map(type, xs), float) == n:
        x = np.fromiter(xs, np.float64, n)
        if (n + k + 1) * max(x.max(), -x.min()) * _TWO51 <= 1e-10:
            c = np.empty(n + 1)
            c[0] = 0.0
            np.cumsum(x, out=c[1:])
            d = c[k:] - c[:-k]
            d /= k
            return d.tolist()
    return funcs.moving_average(xs, k)
