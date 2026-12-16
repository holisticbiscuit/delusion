from itertools import chain
from math import sqrt

try:
    import numpy as np
except ImportError:  # no numpy: the plain loop below still works
    np = None

_LIM = 1 << 25  # |coord| below this keeps float64 arithmetic bit-identical to Python's int/float math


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


def _pairs_in_ranges(X, Y, r2, ii, lo, cnt, cap=1 << 21):
    """Count pairs (ii[k], j) for j in lo[k]..lo[k]+cnt[k]-1, in chunks of at most ~cap pairs."""
    cs = np.cumsum(cnt)
    res = 0
    start = 0
    L = len(cnt)
    while start < L:
        base = int(cs[start - 1]) if start else 0
        end = L if int(cs[-1]) - base <= cap else max(int(np.searchsorted(cs, base + cap, "right")), start + 1)
        c = cnt[start:end]
        a = np.repeat(ii[start:end], c)
        jj = np.arange(int(cs[end - 1]) - base) - np.repeat(cs[start:end] - c - base, c) + np.repeat(lo[start:end], c)
        dx = X[a] - X[jj]
        dy = Y[a] - Y[jj]
        dx *= dx
        dy *= dy
        dx += dy
        res += int(np.count_nonzero(dx <= r2))
        start = end
    return res


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    n = len(points)
    # shortcut: numpy grid only for plain int/float input of |coord| < 2**25 and n >= 40;
    # anything else (subclasses, nan/inf, huge ints, tiny r) runs the original loop.
    if np is None or n < 40 or type(r) not in (int, float) or type(points) not in (list, tuple):
        return _slow(points, r)
    r2 = r * r
    if not (r2 < (1 << 52)) or (r2 != 0 and r2 < 1e-250) or (r != 0 and r2 == 0):
        return _slow(points, r)
    flat = [*chain.from_iterable(points)]
    if len(flat) != 2 * n or {*map(type, flat)} - {int, float}:
        return _slow(points, r)
    f = np.array(flat, dtype=np.float64)
    if not np.isfinite(f).all():
        return _slow(points, r)
    X = f[0::2]
    Y = f[1::2]
    m = max(float(np.abs(f).max()), 0.0)
    if m >= _LIM:
        return _slow(points, r)

    # cells of side >= r (slack covers float rounding), so a close pair is in the same or an adjacent cell
    x0 = X.min()
    y0 = Y.min()
    cell = sqrt(r2) * (1 + 1e-6) + m * 1e-12
    cell = max(cell, float(max(X.max() - x0, Y.max() - y0)) / (1 << 20), 1e-300)
    cx = ((X - x0) / cell).astype(np.int64)
    cy = ((Y - y0) / cell).astype(np.int64)
    W = int(cy.max()) + 3
    nc = (int(cx.max()) + 3) * W
    key = cx * W + cy + 1
    o = np.argsort(key)
    key = key[o]
    X = X[o]
    Y = Y[o]
    idx = np.arange(n)
    LO = np.empty((5, n), np.int64)
    CNT = np.empty((5, n), np.int64)
    offs = (1, W - 1, W, W + 1)  # forward half of the 8 neighbours; same cell handled by j > i
    if nc <= 8 * n + 4096:  # dense table of cell starts/sizes
        counts = np.bincount(key, minlength=nc + W + 2)
        start = np.cumsum(counts) - counts
        LO[0] = idx
        LO[0] += 1
        CNT[0] = start[key]
        CNT[0] += counts[key]
        CNT[0] -= LO[0]
        for k, off in enumerate(offs, 1):
            k2 = key + off
            np.take(start, k2, out=LO[k])
            np.take(counts, k2, out=CNT[k])
    else:  # sparse grid: binary search instead of a table
        LO[0] = idx + 1
        CNT[0] = np.searchsorted(key, key, "right") - LO[0]
        for k, off in enumerate(offs, 1):
            k2 = key + off
            LO[k] = np.searchsorted(key, k2, "left")
            CNT[k] = np.searchsorted(key, k2, "right") - LO[k]
    rows, ii = np.nonzero(CNT > 0)
    if not len(ii):
        return 0
    return _pairs_in_ranges(X, Y, r2, ii, LO[rows, ii], CNT[rows, ii])
