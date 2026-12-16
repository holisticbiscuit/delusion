import numpy as np


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    n = len(points)
    if n < 2:
        return 0
    a = np.asarray(points, dtype=np.float64)
    a = a[np.argsort(a[:, 0], kind="stable")]
    x, y = a[:, 0], a[:, 1]
    r2 = r * r
    # x-window is a superset (padded for float rounding); exact test below.
    # shortcut: float64 math, ints beyond 2**53 may differ from Python ints.
    hi = np.searchsorted(x, x + (r * (1 + 1e-9) + 1e-9), side="right")
    cnt = hi - np.arange(1, n + 1)  # candidates j > i in window
    cnt = np.maximum(cnt, 0)
    total = 0
    start = 0
    cum = np.cumsum(cnt)
    while start < n:  # chunk to bound memory (~4M candidates)
        base = cum[start - 1] if start else 0
        end = max(int(np.searchsorted(cum, base + 4_000_000, side="right")), start + 1)
        c = cnt[start:end]
        m = int(c.sum())
        if m:
            i = np.repeat(np.arange(start, end), c)
            off = np.arange(m) - np.repeat(np.cumsum(c) - c, c)
            j = i + 1 + off
            dx = x[i] - x[j]
            dy = y[i] - y[j]
            total += int(np.count_nonzero(dx * dx + dy * dy <= r2))
        start = end
    return total
