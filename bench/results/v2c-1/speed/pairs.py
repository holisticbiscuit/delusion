"""count_close_pairs: grid-bucketed numpy version, exact vs the O(n^2) loop.

Falls back to the plain loop (_orig) whenever numpy cannot reproduce Python's
arithmetic exactly: non-numeric / ragged / non-finite input, ints above 2**25,
r too large, mixed big ints. shortcut: grid needs range/r < 2**21, else sorted-x sweep.
"""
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


LIM = float(2 ** 25)

def prep(points, r):
    """Return (x, y, rr, cell) float64 arrays/values when numpy path is exact, else None."""
    n = len(points)
    if n < 2:
        return None
    try:
        a = np.array(points)
    except Exception:
        return None
    if a.shape != (n, 2) or a.dtype.kind not in "if":
        return None
    rr = r * r
    try:
        ar = abs(float(r))
    except Exception:
        return None
    if not (ar < float("inf")) or not (abs(float(rr)) < float("inf")):
        return None
    if isinstance(rr, int) and abs(rr) > 2 ** 52:
        return None
    a = a.astype(np.float64, copy=False)
    if not np.isfinite(a).all():
        return None
    m = float(np.abs(a).max())
    if m > LIM:
        if a.dtype.kind == "i":
            return None
        # float path only exact for true floats; mixed big ints could differ
        if not all(type(p[0]) is float and type(p[1]) is float for p in points):
            return None
    return a[:, 0], a[:, 1], rr, ar


def _expand(lo, hi):
    c = hi - lo
    tot = int(c.sum())
    if tot == 0:
        return None, None
    ii = np.repeat(np.arange(len(lo)), c)
    start = np.cumsum(c) - c
    jj = np.arange(tot) - np.repeat(start - lo, c)
    return ii, jj


def _cnt(x, y, rr, ii, jj):
    if ii is None:
        return 0
    dx = x[ii] - x[jj]
    dy = y[ii] - y[jj]
    return int(np.count_nonzero(dx * dx + dy * dy <= rr))


def xsort(points, r):
    p = prep(points, r)
    if p is None:
        return _orig(points, r)
    x, y, rr, ar = p
    o = np.argsort(x, kind="stable")
    x = x[o]; y = y[o]
    n = len(x)
    hi = np.searchsorted(x, x + ar * (1 + 1e-6) + 1e-300, side="right")
    lo = np.arange(1, n + 1)
    ii, jj = _expand(lo, np.maximum(hi, lo))
    return _cnt(x, y, rr, ii, jj)


def grid(points, r):
    p = prep(points, r)
    if p is None:
        return _orig(points, r)
    x, y, rr, ar = p
    cell = ar * (1 + 1e-6) if ar > 0 else 1.0
    x0 = x.min(); y0 = y.min()
    if max(x.max() - x0, y.max() - y0) / cell >= 2 ** 21:
        return xsort(points, r)
    cx = ((x - x0) / cell).astype(np.int64) + 1
    cy = ((y - y0) / cell).astype(np.int64) + 1
    stride = int(cy.max()) + 2
    key = cx * stride + cy
    o = np.argsort(key, kind="stable")
    key = key[o]; x = x[o]; y = y[o]
    n = len(key)
    ar_n = np.arange(n)
    # same cell: j > i
    hi0 = np.searchsorted(key, key, side="right")
    los = [ar_n + 1]; his = [hi0]
    for d in (stride - 1, stride, stride + 1, 1):
        t = key + d
        los.append(np.searchsorted(key, t, side="left"))
        his.append(np.searchsorted(key, t, side="right"))
    lo = np.concatenate(los); hi = np.concatenate(his)
    c = hi - lo
    tot = int(c.sum())
    if tot == 0:
        return 0
    ii = np.repeat(np.tile(ar_n, 5), c)
    start = np.cumsum(c) - c
    jj = np.arange(tot) - np.repeat(start - lo, c)
    return _cnt(x, y, rr, ii, jj)


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    p = prep(points, r)
    if p is None:
        return _orig(points, r)
    x, y, rr, ar = p
    cell = ar * (1 + 1e-6) if ar > 0 else 1.0
    x0 = x.min(); y0 = y.min()
    nx = int((x.max() - x0) / cell) + 1
    ny = int((y.max() - y0) / cell) + 1
    n = len(x)
    if (nx + 2) * (ny + 2) > 8 * n + 4096:
        return grid(points, r)
    cx = ((x - x0) / cell).astype(np.int64) + 1
    cy = ((y - y0) / cell).astype(np.int64) + 1
    stride = ny + 2
    key = cx * stride + cy
    o = np.argsort(key)
    key = key[o]; x = x[o]; y = y[o]
    size = (nx + 2) * stride + 3
    start = np.zeros(size + 1, np.int64)
    np.cumsum(np.bincount(key, minlength=size), out=start[1:])
    ar_n = np.arange(n)
    lo = np.concatenate((ar_n + 1, start[key + (stride - 1)]))
    hi = np.concatenate((start[key + 2], start[key + (stride + 2)]))
    c = hi - lo
    tot = int(c.sum())
    if tot == 0:
        return 0
    ii = np.repeat(np.concatenate((ar_n, ar_n)), c)
    jj = np.arange(tot) - np.repeat(np.cumsum(c) - c - lo, c)
    return _cnt(x, y, rr, ii, jj)
