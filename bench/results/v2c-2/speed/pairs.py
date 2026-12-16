from itertools import chain

import numpy as np


def _slow(points, r):
    """The original O(n^2) loop: reference behaviour, and the fallback for odd input."""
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


def _array(points, r):
    """(n, 2) float64 whose arithmetic matches Python's for these values, else None."""
    if type(points) is not list or type(r) not in (int, float) or len(points) < 32:  # below ~32 points the plain loop is faster than numpy setup
        return None
    if r != r or r in (float("inf"), float("-inf")):
        return None
    try:
        if set(map(len, points)) != {2}:  # also keeps fromiter from ignoring extra items
            return None
        n = len(points)
        a = np.fromiter(chain.from_iterable(points), float, 2 * n).reshape(n, 2)
    except Exception:
        return None
    if type(r) is int and abs(r) >= 2**25:
        return None
    # |v| < 2**25: int squares and sums stay exact in float64, so == the Python int result.
    # The test is False for nan/inf, which go to the exact path below.
    if not np.abs(a).max() < 2**25:
        try:
            b = np.array(points)
        except Exception:
            return None
        # big ints would round in float64: only genuine float input is allowed through
        return b if b.ndim == 2 and b.shape[1] == 2 and b.dtype.kind == "f" and np.isfinite(b).all() else None
    return a


def _sweep(a, r):
    """Fallback for dense or tiny-r input: sort by x, compare each point with the next x-window, chunked."""
    o = np.argsort(a[:, 0], kind="stable")
    xs = a[o, 0]
    ys = a[o, 1]
    n = len(xs)
    r2 = r * r
    hi = np.searchsorted(xs, xs + (abs(r) * (1 + 1e-9) + 1e-9), "right")
    cnt = hi - np.arange(1, n + 1)
    cs = np.cumsum(cnt)
    total = 0
    start = 0
    while start < n:
        base = cs[start - 1] if start else 0
        end = min(max(int(np.searchsorted(cs, base + (1 << 21), "right")), start + 1), n)
        c = cnt[start:end]
        m = int(c.sum())
        if m:
            i = np.repeat(np.arange(start, end), c)
            j = i + 1 + np.arange(m) - np.repeat(np.cumsum(c) - c, c)
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            total += int(np.count_nonzero(dx * dx + dy * dy <= r2))
        start = end
    return total


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.

    Uniform grid with cell side just over r: a point can only pair with its own cell and
    4 of the 8 neighbours (each pair is seen once). Candidates are then checked with the
    exact test above. Anything unusual (not a list, odd types, nan/inf, huge ints) runs
    the original loop, so values, types and exceptions stay the same.
    """
    a = _array(points, r)
    if a is None:
        return _slow(points, r)
    x = a[:, 0]
    y = a[:, 1]
    n = len(x)
    cell = abs(r) * (1 + 1e-6) + 1e-9  # slack so float rounding never puts a pair 2 cells apart
    cx = np.floor((x - x.min()) / cell).astype(np.int64)
    cy = np.floor((y - y.min()) / cell).astype(np.int64)
    ny = int(cy.max()) + 3
    ncell = (int(cx.max()) + 3) * ny
    if ncell > 1 << 22:  # r tiny against the spread: cell table too big
        return _sweep(a, r)
    key = cx * ny + (cy + 1)
    o = np.argsort(key)
    k = key[o]
    xs = x[o]
    ys = y[o]
    cs = np.zeros(ncell + ny + 4, np.int64)  # cs[t] = number of points in cells < t
    np.cumsum(np.bincount(key, minlength=ncell + ny + 3), out=cs[1:])
    idx = np.arange(n)
    lb = cs[k + ny - 1]  # next column: cells k+ny-1 .. k+ny+1 are one run in sorted order
    c = np.concatenate((cs[k + 2] - idx - 1, cs[k + ny + 2] - lb))  # rest of own cell + cell k+1; next column
    m = int(c.sum())
    if m > 1 << 22:  # many points per cell: chunked sweep bounds memory
        return _sweep(a, r)
    i = np.repeat(np.concatenate((idx, idx)), c)
    j = np.arange(m) + np.repeat(np.concatenate((idx + 1, lb)) - (np.cumsum(c) - c), c)
    dx = xs[i] - xs[j]
    dy = ys[i] - ys[j]
    return int(np.count_nonzero(dx * dx + dy * dy <= r * r))
