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
    # KD-tree finds candidates with a slightly padded radius (its own rounding
    # may differ at the boundary); the exact original test then filters them.
    pad = 1e-9 * r + 1e-12 * float(np.abs(p).max()) + 1e-12
    pairs = cKDTree(p).query_pairs(r + pad, output_type="ndarray")
    d = p[pairs[:, 0]] - p[pairs[:, 1]]
    return int(np.count_nonzero(d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1] <= r * r))
