from itertools import chain

try:
    import numpy as np
except ImportError:  # no numpy: the plain loop below still gives the right answer
    np = None

_SMALL = 64        # below this the plain loop is cheaper than numpy setup (and keeps its exact errors)
_LIM = 1 << 25     # ints/mixed coords under this make float64 dx*dx+dy*dy exact
_CH = 1 << 21      # candidate pairs per numpy chunk (bounds memory)


def _brute(points, r):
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
    if np is None or len(points) < _SMALL:
        return _brute(points, r)
    # fast path only for plain int/float input it can do exactly; anything else goes to the loop
    if type(r) not in (int, float) or not (0 <= r < _LIM):
        return _brute(points, r)
    try:
        n = len(points)
        if set(map(len, points)) != {2}:
            return _brute(points, r)
        flat = list(chain.from_iterable(points))
        ts = set(map(type, flat))
        if not ts <= {int, float}:
            return _brute(points, r)
        a = np.array(flat, dtype=np.float64)
    except Exception:
        return _brute(points, r)
    if not np.isfinite(a).all() or (ts != {float} and np.abs(a).max() >= _LIM):
        return _brute(points, r)
    a = a.reshape(n, 2)
    x, y = a[:, 0], a[:, 1]
    rr = r * r

    # Uniform grid, cell >= r (1e-9 slack for rounding): a close pair sits in the same or an adjacent cell.
    xmin = x.min(); ymin = y.min()
    span = float(max(x.max() - xmin, y.max() - ymin))
    gmax = min(2048, max(64, int((4 * n) ** 0.5)))
    w = max(r * (1 + 1e-9), span / gmax)  # bigger cells are still correct, just more candidates
    if not w > 0:
        w = 1.0
    cx = ((x - xmin) / w).astype(np.int64)
    cy = ((y - ymin) / w).astype(np.int64)
    G = int(max(cx.max(), cy.max())) + 3  # +1 padding each side so neighbour ids never wrap
    cell = (cx + 1) * G + (cy + 1)
    o = np.argsort(cell, kind='stable')
    cell = cell[o]; x = x[o]; y = y[o]
    start = np.zeros(G * G + 1, dtype=np.int64)
    np.cumsum(np.bincount(cell, minlength=G * G), out=start[1:])
    idx = np.arange(n)
    total = 0
    # each pair once: rest of own cell, then 4 "forward" neighbour cells
    for off in (0, G - 1, G, G + 1, 1):
        if off == 0:
            lo = idx + 1; hi = start[cell + 1]
        else:
            c2 = cell + off
            lo = start[c2]; hi = start[c2 + 1]
        cnt = hi - lo
        cs = np.cumsum(cnt)
        if int(cs[-1]) == 0:
            continue
        s = 0
        while s < n:
            base = int(cs[s - 1]) if s else 0
            e = int(np.searchsorted(cs, base + _CH, 'right'))
            if e <= s:
                e = s + 1
            c = cnt[s:e]
            m = int(cs[e - 1]) - base
            if m:
                ii = np.repeat(idx[s:e], c)
                jj = np.arange(m) + np.repeat(lo[s:e] - (cs[s:e] - c - base), c)
                dx = x[ii] - x[jj]
                dy = y[ii] - y[jj]
                total += int(np.count_nonzero(dx * dx + dy * dy <= rr))
            s = e
    return total
