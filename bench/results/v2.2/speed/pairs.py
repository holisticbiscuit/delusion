import numpy as np
from scipy.spatial import cKDTree
from itertools import chain
from concurrent.futures import ThreadPoolExecutor

_pool = ThreadPoolExecutor(max_workers=2)


def _build_query(arr, r):
    tree = cKDTree(arr, leafsize=16)
    return tree, len(tree.query_pairs(r, output_type='ndarray'))


def count_close_pairs(points, r):
    """Count pairs (i < j) of points whose Euclidean distance is <= r.

    points: list of (x, y) tuples of ints or floats. r: non-negative number.
    A pair counts when dx*dx + dy*dy <= r*r.
    """
    n = len(points)
    if n < 2:
        return 0
    arr = np.fromiter(chain.from_iterable(points), dtype=np.float64,
                      count=n * 2).reshape(n, 2)
    r_abs = abs(r)
    if n < 200:
        tree = cKDTree(arr, leafsize=16)
        return len(tree.query_pairs(r_abs, output_type='ndarray'))
    median_x = np.median(arr[:, 0])
    left_mask = arr[:, 0] <= median_x
    n_left = int(left_mask.sum())
    if n_left < 2 or n - n_left < 2:
        tree = cKDTree(arr, leafsize=16)
        return len(tree.query_pairs(r_abs, output_type='ndarray'))
    arr_left = np.ascontiguousarray(arr[left_mask])
    arr_right = np.ascontiguousarray(arr[~left_mask])
    f1 = _pool.submit(_build_query, arr_left, r_abs)
    f2 = _pool.submit(_build_query, arr_right, r_abs)
    tree_l, pairs_l = f1.result()
    tree_r, pairs_r = f2.result()
    cross = tree_l.count_neighbors(tree_r, r_abs)
    return pairs_l + pairs_r + cross
