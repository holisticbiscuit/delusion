import numpy as np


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
    # shortcut: numpy path only where float64/int64 arithmetic equals Python's exactly;
    # small n, odd types, NaN/inf or huge values take the original loop.
    if n < 64 or type(r) not in (int, float):
        return _slow(points, r)
    try:
        a = np.array([v for p in points for v in p])
        if a.size != 2 * n or not (0 <= r < 2**26):
            return _slow(points, r)
        if a.dtype == np.float64:
            if not (np.abs(a) < 2**53).all():  # also rejects NaN/inf
                return _slow(points, r)
            rr = float(r) * float(r)
            if rr != r * r:
                return _slow(points, r)
        elif a.dtype == np.int64 and type(r) is int and np.abs(a).max() < 2**29:
            rr = r * r
        else:
            return _slow(points, r)
    except (TypeError, ValueError, OverflowError):
        return _slow(points, r)
    a = a.reshape(n, 2)
    return _sweep(a[:, 0], a[:, 1], r, rr)


def _sweep(x, y, r, rr):
    n = len(x)
    o = np.argsort(x)
    x = x[o]
    y = y[o]
    # widened so float rounding at dx ~ r never drops a pair; the exact test below decides
    w = r * (1 + 1e-9) + 1e-300 if x.dtype == np.float64 else r
    kmax = int((np.searchsorted(x, x + w, "right") - np.arange(n)).max()) - 1
    dx = np.empty(n, x.dtype)
    dy = np.empty(n, x.dtype)
    count = 0
    for k in range(1, min(kmax, n - 1) + 1):
        m = n - k
        u, v = dx[:m], dy[:m]
        np.subtract(x[k:], x[:m], out=u)
        np.subtract(y[k:], y[:m], out=v)
        np.multiply(u, u, out=u)
        np.multiply(v, v, out=v)
        np.add(u, v, out=u)
        count += int(np.count_nonzero(u <= rr))
    return count
