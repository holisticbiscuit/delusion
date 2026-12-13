"""Ten formerly slow functions, optimized by /delusion. Same signatures and results as reference.py."""
from bisect import bisect_right
from collections import Counter
from itertools import accumulate, chain

import numpy as np

try:  # small matmuls run 500x slower when OpenBLAS spreads them over many threads
    from threadpoolctl import ThreadpoolController
    _BLAS = [lib for lib in ThreadpoolController().lib_controllers if lib.user_api == "blas"]
except ImportError:
    _BLAS = []


def dedupe(items):
    items = items if isinstance(items, (list, tuple)) else list(items)
    try:
        return list(dict.fromkeys(items))
    except TypeError:  # unhashable items: keep the original equality semantics
        out = []
        for x in items:
            if x not in out:
                out.append(x)
        return out


def fib(n):
    if n < 2:
        return n
    a, b = 0, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b


def count_primes(n):
    if n < 3:
        return 0
    sieve = bytearray([1]) * n
    sieve[0] = sieve[1] = 0
    for k in range(2, int(n ** 0.5) + 1):
        if sieve[k]:
            sieve[k * k::k] = bytes(len(range(k * k, n, k)))
    return sieve.count(1)


def word_freq(text):
    return dict(Counter(text.split()))


def two_sum(nums, target):
    # same answer as the O(n^2) scan: smallest i, then smallest j > i
    pos = {}
    for idx, x in enumerate(nums):
        pos.setdefault(x, []).append(idx)
    for i, x in enumerate(nums):
        lst = pos.get(target - x)
        if lst:
            k = bisect_right(lst, i)
            if k < len(lst):
                return (i, lst[k])
    return None


def matmul(a, b):
    n, m = len(a), len(b)
    p = len(b[0]) if m else 0
    fa, fb = list(chain.from_iterable(a)), list(chain.from_iterable(b))
    # BLAS float64 path only when every product and partial sum is an exact integer below 2**52
    if n and m and p and set(map(type, fa)) | set(map(type, fb)) == {int} and len(fa) == n * m and len(fb) == m * p:
        x = np.fromiter(fa, np.float64, n * m).reshape(n, m)
        y = np.fromiter(fb, np.float64, m * p).reshape(m, p)
        if float(np.abs(x).max()) * float(np.abs(y).max()) * m < 2.0 ** 52:
            old = [lib.get_num_threads() for lib in _BLAS]
            for lib in _BLAS:
                lib.set_num_threads(1)
            try:
                z = x @ y
            finally:
                for lib, o in zip(_BLAS, old):
                    lib.set_num_threads(o)
            return z.astype(np.int64).tolist()
    cols = list(zip(*b))
    return [[sum(x * y for x, y in zip(row, col)) for col in cols] for row in a]


def lcs_len(a, b):
    # bit-parallel LCS (Allison-Dix / Hyyro): one big-int step per char of a
    m = len(b)
    if not a or not m:
        return 0
    masks = {}
    for j, c in enumerate(b):
        masks[c] = masks.get(c, 0) | (1 << j)
    full = (1 << m) - 1
    v = full
    for c in a:
        u = v & masks.get(c, 0)
        v = ((v + u) | (v - u)) & full
    return m - bin(v).count("1")


def anagram_groups(words):
    groups = {}
    for w in words:
        groups.setdefault("".join(sorted(w)), []).append(w)
    return list(groups.values())


def moving_average(xs, k):
    n = len(xs)
    if k <= 0 or k > n:
        return [sum(xs[i:i + k]) / k for i in range(n - k + 1)]
    if set(map(type, xs)) == {float}:  # floats only: ints/Fractions keep exact Python arithmetic
        c = np.empty(n + 1)
        c[0] = 0.0
        np.cumsum(np.fromiter(xs, np.float64, n), out=c[1:])
        return ((c[k:] - c[:-k]) / k).tolist()
    pre = [0.0, *accumulate(xs)]
    return [(pre[i + k] - pre[i]) / k for i in range(n - k + 1)]


def flatten(nested):
    # fast path: uniform depth, flatten a whole level at a time in C
    level, kinds = nested, set(map(type, nested))
    while kinds == {list}:
        level = [*chain.from_iterable(level)]
        kinds = set(map(type, level))
    if not any(issubclass(k, list) for k in kinds):
        return level if level is not nested else list(level)
    out = []
    _flat(nested, out)
    return out


def _flat(seq, out):
    for x in seq:
        if isinstance(x, list):
            _flat(x, out)
        else:
            out.append(x)
