"""anagram_groups: ASCII words joined by NUL, sorted per row in numpy, bytes keys, C-loop grouping."""
from collections import defaultdict, deque
import numpy as np
from funcs import anagram_groups as _inc


def anagram_groups(words):
    if type(words) not in (list, tuple) or len(words) < 32:
        return _inc(words)
    try:
        s = "\0".join(words)
    except TypeError:
        return _inc(words)
    n = len(words)
    if s.count("\0") != n - 1 or not s.isascii():
        return _inc(words)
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
        return _inc(words)
    m = np.zeros(L * n, np.uint8)  # column-major: row r holds the r-th char of every word
    m[rank * n + wid] = b[idx]
    m = m.reshape(L, n)
    if L <= 10:  # sorting network across rows: vectorised over all words
        t = np.empty(n, np.uint8)
        for i in range(L):
            for j in range(i + 1, L):
                np.minimum(m[i], m[j], out=t)
                np.maximum(m[i], m[j], out=m[j])
                m[i] = t
        m = np.ascontiguousarray(m.T)
    else:
        m = np.ascontiguousarray(np.sort(m.T, axis=1))
    keys = m.view(f"S{L}").ravel().tolist()
    dd = defaultdict(list)
    deque(map(list.append, map(dd.__getitem__, keys), words), maxlen=0)
    return list(dd.values())
