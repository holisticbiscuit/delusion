import math, itertools
import numpy as np


def _orig(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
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

_LIM = 1 << 25
_BIG = 1e100
_fi = np.fromiter
_chain = itertools.chain.from_iterable


def _prep(points, r):
    tr = type(r)
    if tr is not int and tr is not float:
        return None
    try:
        r2 = r * r
        n = len(points)
        ts = set(map(type, _chain(points)))
        if not ts <= {int, float}:
            return None
        a = _fi(_chain(points), np.float64, 2 * n)  # raises on ragged / short rows
    except Exception:
        return None
    m = float(np.abs(a).max())
    if not m <= (_LIM if int in ts else _BIG):  # also rejects nan/inf
        return None
    if type(r2) is int:
        if r2 >= (1 << 53):
            return None
        r2f = float(r2)
    else:
        r2f = r2
    if not 0 <= r2f <= 1e200:
        return None
    return a[0::2], a[1::2], r2, math.sqrt(r2f) * (1 + 1e-9) + 1e-150


def _count(xs, ys, lo, hi, r2, step=1 << 21):
    """Pairs (i, j) with lo[i] <= j < hi[i] within r2, expanded in blocks of <= ~step candidates."""
    cnt = hi - lo
    cs = np.cumsum(cnt)
    if int(cs[-1]) == 0:
        return 0
    total = 0
    a = 0
    n = len(cnt)
    while a < n:
        base = int(cs[a - 1]) if a else 0
        b = max(int(cs.searchsorted(base + step, "right")), a + 1) if cs[-1] - base > step else n
        c = cnt[a:b]
        tot = int(cs[b - 1]) - base
        if tot:
            i = np.repeat(np.arange(a, b), c)
            j = np.arange(tot) + np.repeat(lo[a:b] - (cs[a:b] - base - c), c)
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            total += int(np.count_nonzero(dx * dx + dy * dy <= r2))
        a = b
    return total


def count_close_pairs(points, r):
    if len(points) < 32:  # numpy overhead beats the plain loop below this
        return _orig(points, r)
    p = _prep(points, r)
    if p is None:
        return _orig(points, r)
    x, y, r2, R = p
    n = len(x)
    xm = x.min(); ym = y.min()
    if (x.max() - xm) / R > 1e6 or (y.max() - ym) / R > 1e6:
        return _orig(points, r)  # shortcut: degenerate cell count (tiny r vs spread); upgrade: hash cells
    cx = ((x - xm) / R).astype(np.int64)
    cy = ((y - ym) / R).astype(np.int64)
    W = int(cy.max()) + 3
    key = cx * W + cy + W
    M = (int(cx.max()) + 3) * W + 2
    o = np.argsort(key)
    ks = key[o]
    xs = x[o]; ys = y[o]
    idx = np.arange(n)
    if M <= (1 << 22):
        S = np.zeros(M + 1, np.int64)
        np.cumsum(np.bincount(ks, minlength=M), out=S[1:])
        ranges = ((idx + 1, S[ks + 2]), (S[ks + (W - 1)], S[ks + (W + 2)]))
    else:
        ss = ks.searchsorted
        ranges = ((idx + 1, ss(ks + 1, "right")), (ss(ks + (W - 1), "left"), ss(ks + (W + 1), "right")))
    with np.errstate(all="ignore"):
        return sum(_count(xs, ys, lo, hi, r2) for lo, hi in ranges)
