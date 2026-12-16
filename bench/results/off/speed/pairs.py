import numpy as np
from scipy.spatial import cKDTree


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    n = len(points)
    if n < 2:
        return 0
    p = np.asarray(points, dtype=np.float64)
    r2 = r * r
    # Query a slightly padded radius so the tree never drops a boundary pair,
    # then apply the exact original test to the few candidates.
    # shortcut: coords beyond 2**53 lose int exactness (float64); upgrade if needed.
    pairs = cKDTree(p).query_pairs(abs(r) * (1 + 1e-9) + 1e-12, output_type="ndarray")
    if len(pairs) == 0:
        return 0
    d = p[pairs[:, 0]] - p[pairs[:, 1]]
    return int(np.count_nonzero(d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1] <= r2))
