"""Ten formerly slow functions, optimized by /delusion. Same signatures and results as reference.py."""
from array import array
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from fractions import Fraction
from itertools import accumulate, chain, repeat
from math import isqrt
from operator import index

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


_FIB = [0, 1]
for _ in range(998):
    _FIB.append(_FIB[-1] + _FIB[-2])
_FIB = tuple(_FIB)  # F(0)..F(999), built once at import


def fib(n):
    if n < 2:
        return n  # negatives, bools, small floats: as the reference
    if not isinstance(n, int):  # floats, numpy ints...: the reference recursion keeps their result type
        return fib(n - 1) + fib(n - 2)
    try:
        return _FIB[n]
    except IndexError:
        pass
    a, b = 0, 1  # fast doubling: F(2k) = F(k)(2F(k+1) - F(k)), F(2k+1) = F(k)^2 + F(k+1)^2
    for bit in bin(n)[2:]:
        c, d = a * (2 * b - a), a * a + b * b
        a, b = (d, c + d) if bit == "1" else (c, d)
    return a


def _prime_count_table(limit):
    s = np.ones(limit, bool)
    s[:2] = False
    for p in range(2, isqrt(limit - 1) + 1):
        if s[p]:
            s[p * p::p] = False
    t = array("I")  # array indexing returns a plain int, cheaper than a numpy scalar
    t.frombytes(np.cumsum(s, dtype=np.uint32).tobytes())
    return t


_PI_N = 1 << 20
_PI = _prime_count_table(_PI_N)  # _PI[k] = number of primes <= k; 4 MB, built once at import


def _count_primes_general(n):
    n = index(n)  # reference's range(2, n) rejects floats the same way
    if n < 3:
        return 0
    if n <= _PI_N:
        return _T[n]
    h = n // 2  # odd-only sieve: slot i stands for 2i + 1
    sieve = bytearray([1]) * h
    sieve[0] = 0
    zeros = memoryview(bytes(h))
    for i in range(1, (isqrt(n - 1) - 1) // 2 + 1):
        if sieve[i]:
            p = 2 * i + 1
            s = p * p // 2
            sieve[s::p] = zeros[:(h - 1 - s) // p + 1]
    return sieve.count(1) + 1  # + 1 for the prime 2


_T = array("I", [0])
_T.extend(_PI)  # _T[n] = number of primes < n: a hit is one index, no n - 1
del _PI  # _T replaces it, so memory stays 4 MB


def count_primes(n):
    try:
        return _T[n] if n >= 0 else _count_primes_general(n)
    except IndexError:  # past the table
        return _count_primes_general(n)


def word_freq(text):
    return dict(Counter(text.split()))


def two_sum(nums, target):
    if type(target) is not int or not set(map(type, nums)) <= {int, bool}:
        # floats, lists, ...: x + y == target is not the same as a hash lookup of target - x
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    return (i, j)
        return None
    n = len(nums)
    try:
        arr = np.fromiter(nums, np.int64, n)
        ok = abs(target) < 2 ** 62 and (not n or (int(arr.min()) > -2 ** 62 and int(arr.max()) < 2 ** 62))
    except OverflowError:
        ok = False
    if ok:
        # values v with target - v also present; duplicates may add false candidates, checked below
        cand = np.intersect1d(arr, target - arr, assume_unique=True).tolist()
        if len(cand) <= 64:
            best = None
            for v in cand:
                hit = np.flatnonzero(arr == v)
                if hit.size and (best is None or hit[0] < best[0]):  # empty hit: a false candidate
                    i = int(hit[0])
                    hit = np.flatnonzero(arr[i + 1:] == target - v)
                    if hit.size:
                        best = (i, i + 1 + int(hit[0]))
            return best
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
    n, m, p = len(a), len(b), len(b[0])
    if n and p and set(map(len, a)) == {m} and set(map(len, b)) == {p}:
        fa, fb = list(chain.from_iterable(a)), list(chain.from_iterable(b))
        # BLAS float64 path only when every product and partial sum is an exact integer below 2**52
        if set(map(type, fa)) | set(map(type, fb)) <= {int, bool}:
            try:
                x = np.fromiter(fa, np.int64, n * m).reshape(n, m).astype(np.float64)
                y = np.fromiter(fb, np.int64, m * p).reshape(m, p).astype(np.float64)
            except OverflowError:
                x = None
            if x is not None and float(np.abs(x).max()) * float(np.abs(y).max()) * m < 2.0 ** 52:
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
        return [[sum(map(mul, row, col)) for col in cols] for row in a]
    out = [[0] * p for _ in range(n)]  # ragged input: the reference loop, errors included
    for i in range(n):
        for j in range(p):
            for k in range(m):
                out[i][j] += a[i][k] * b[k][j]
    return out


def mul(x, y):
    return x * y


_EQ_SAFE = {str, int, bool, bytes}  # hash/eq agree with == for these


def lcs_len(a, b):
    # two str: masks via str.translate + int(.., 2), stepping over the shorter string (LCS is symmetric)
    if type(a) is not str or type(b) is not str:
        return _lcs_len_general(a, b)
    if len(a) > len(b):
        a, b = b, a
    m = len(b)
    if not a:
        return 0
    chars = set(b)
    if len(chars) > 24:  # many distinct chars: one translate per char stops paying
        return _lcs_len_general(a, b)
    r = b[::-1]
    zero = dict.fromkeys(map(ord, chars), 48)  # "0" for every char of b, "1" for the one being masked
    masks = {c: int(r.translate(zero | {ord(c): 49}), 2) for c in chars}
    v = (1 << m) - 1
    for mk in map(masks.get, a, repeat(0)):
        u = v & mk
        v = (v + u) | (v ^ u)
    return m - (v & ((1 << m) - 1)).bit_count()


def _lcs_len_general(a, b):
    # bit-parallel LCS (Allison-Dix / Hyyro): one big-int step per char of a
    m = len(b)
    if not a or not m:
        return 0
    if not (type(a) is str and type(b) is str or set(map(type, a)) | set(map(type, b)) <= _EQ_SAFE):
        # dict keys match by identity first (nan, custom __eq__): use the reference DP with ==
        prev = [0] * (m + 1)
        for ca in a:
            cur = [0]
            for j, cb in enumerate(b):
                cur.append(prev[j] + 1 if ca == cb else max(prev[j + 1], cur[j]))
            prev = cur
        return prev[-1]
    masks = {}
    for j, c in enumerate(b):
        masks[c] = masks.get(c, 0) | (1 << j)
    v = (1 << m) - 1
    for mk in map(masks.get, a, repeat(0)):
        u = v & mk
        v = (v + u) | (v ^ u)  # carries above bit m never flow down, so mask once at the end
    return m - (v & ((1 << m) - 1)).bit_count()


def anagram_groups(words):
    # ASCII str words without NUL, 32+ of them: sort every word's letters at once in numpy
    if type(words) not in (list, tuple) or len(words) < 32:
        return _anagram_groups_general(words)
    try:
        s = "\0".join(words)
    except TypeError:
        return _anagram_groups_general(words)
    n = len(words)
    if s.count("\0") != n - 1 or not s.isascii():
        return _anagram_groups_general(words)
    b = np.frombuffer(s.encode(), np.uint8)
    z = b == 0
    idx = np.flatnonzero(~z)
    wid = np.cumsum(z, dtype=np.int32)[idx]  # word id of each character
    starts = np.zeros(n, np.int32)
    starts[1:] = np.flatnonzero(z)
    starts[1:] += 1
    rank = idx - starts[wid]
    L = int(rank.max()) + 1 if idx.size else 0
    if L == 0:
        return _anagram_groups_general(words)
    m = np.zeros(L * n, np.uint8)  # row r holds the r-th char of every word, NUL padded
    m[rank * n + wid] = b[idx]
    m = m.reshape(L, n)
    if L <= 10:  # sorting network across rows, vectorised over all words
        t = np.empty(n, np.uint8)
        for i in range(L):
            for j in range(i + 1, L):
                np.minimum(m[i], m[j], out=t)
                np.maximum(m[i], m[j], out=m[j])
                m[i] = t
        m = np.ascontiguousarray(m.T)
    else:
        m = np.ascontiguousarray(np.sort(m.T, axis=1))  # the bytes view below needs contiguous rows
    keys = m.view(f"S{L}").ravel().tolist()  # padding NULs sort first, so S's trailing-NUL strip never merges keys
    dd = defaultdict(list)
    deque(map(list.append, map(dd.__getitem__, keys), words), maxlen=0)
    return list(dd.values())


def _anagram_groups_general(words):
    words = words if isinstance(words, (list, tuple)) else list(words)
    try:
        keys = list(map(tuple, map(sorted, words)))
        groups = {}  # grouping loop runs in C: setdefault(key, fresh list).append(word)
        deque(map(list.append, map(groups.setdefault, keys, iter(list, None)), words), maxlen=0)
        return list(groups.values())
    except TypeError:  # unsortable or unhashable elements: the reference scan, errors included
        groups = []
        for w in words:
            for g in groups:
                if sorted(g[0]) == sorted(w):
                    g.append(w)
                    break
            else:
                groups.append([w])
        return groups


def moving_average(xs, k):
    n = len(xs)
    kinds = set(map(type, xs)) if 0 < k <= n else None
    if kinds == {float}:
        x = np.fromiter(xs, np.float64, n)
        c = np.empty(n + 1)
        c[0] = 0.0
        e = np.empty(n + 1)
        e[0] = 0.0
        with np.errstate(all="ignore"):  # inf/nan get flagged below and redone like the reference
            np.cumsum(x, out=c[1:])
            # every window's error (ours + the reference's own) is below 2 eps k (n + k + 1) max|x|
            # (|prefix| <= n max|x|); when that is under 1e-10 k, plain prefix differences do
            if (n + k + 1) * max(x.max(), -x.min()) * 2.0 ** -51 <= 1e-10:
                return ((c[k:] - c[:-k]) / k).tolist()
            # TwoSum: the exact rounding error of every cumsum step, so prefix differences
            # can be corrected and their remaining error bounded
            cp, cn = c[:-1], c[1:]
            bp = cn - cp
            np.cumsum((cp - (cn - bp)) + (x - bp), out=e[1:])
            d = c[k:] - c[:-k]
            s = d + (e[k:] - e[:-k])
            a = np.cumsum(np.abs(x))
            w = a[k - 1:] - np.concatenate(([0.0], a[:-k]))  # sum of |x| in each window
            err = (abs(d) + abs(s) + (k + 1) * w + n * float(np.abs(e).max())) * 2.0 ** -52
            bad = np.flatnonzero(~(err <= 1e-10 * np.maximum(k, np.abs(s))))
        out = (s / k).tolist()
        for i in bad.tolist():
            out[i] = sum(xs[i:i + k]) / k
        return out
    if kinds and (kinds <= {int, bool} or kinds == {Fraction}):  # exact: prefix differences are exact
        pre = [0, *accumulate(xs)]
        return [(pre[i + k] - pre[i]) / k for i in range(n - k + 1)]
    return [sum(xs[i:i + k]) / k for i in range(n - k + 1)]


def flatten(nested):
    # fast path: uniform depth, flatten a whole level at a time in C
    level = nested if type(nested) is list else list(nested)
    kinds = set(map(type, level))
    depth = 0
    while kinds == {list} and depth < 1000:  # a list that contains itself never ends: _flat raises RecursionError like the reference
        out = []
        deque(map(out.extend, level), maxlen=0)  # extend per sublist, looped in C
        level = out
        kinds = set(map(type, level))
        depth += 1
    if not any(issubclass(k, list) for k in kinds):
        return level if level is not nested else list(level)
    out = []
    _flat(level, out)
    return out


def _flat(seq, out):
    for x in seq:
        if isinstance(x, list):
            _flat(x, out)
        else:
            out.append(x)
