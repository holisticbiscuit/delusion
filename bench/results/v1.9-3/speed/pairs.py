from itertools import chain

import numpy as np

_LIM = float(2 ** 25)  # |coord| below this: float64 math is exact for int inputs too


def _slow(points, r):
    count = 0
    n = len(points)
    for i in range(n):
        xi, yi = points[i]
        for j in range(i + 1, n):
            xj, yj = points[j]
            dx = xi - xj
            dy = yi - yj
            if dx * dx + dy * dy <= r * r:
                count += 1
    return count


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    n = len(points)
    if n < 2:
        return 0
    # shortcut: small n, odd types, huge or non-finite values use the plain loop
    if n < 40 or type(r) not in (int, float) or not abs(r) < _LIM:
        return _slow(points, r)
    try:
        a = np.fromiter(chain.from_iterable(points), dtype=np.float64)
    except (TypeError, ValueError, OverflowError):
        return _slow(points, r)
    if a.size != 2 * n or not np.abs(a).max() < _LIM:
        return _slow(points, r)
    a = a.reshape(n, 2)
    a = a[np.argsort(a[:, 0], kind="stable")]
    x = a[:, 0].copy()
    y = a[:, 1].copy()
    ra = abs(r)
    r2 = r * r
    count = 0
    for k in range(1, n):
        dx = x[k:] - x[:-k]
        if dx.min() > ra:  # x sorted: every longer shift is farther still
            break
        dy = y[k:] - y[:-k]
        count += int(np.count_nonzero(dx * dx + dy * dy <= r2))
    return count
