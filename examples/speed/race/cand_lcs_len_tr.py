from itertools import repeat
from funcs import lcs_len as _inc, _EQ_SAFE


def lcs_len(a, b):
    # bit-parallel LCS; masks built with str.translate + int(.., 2); the longer string is the bit vector
    if type(a) is not str or type(b) is not str:
        return _inc(a, b)
    if len(a) > len(b):
        a, b = b, a  # LCS is symmetric: step over the shorter string, keep the vector wide
    m = len(b)
    if not a:
        return 0
    chars = set(b)
    if len(chars) > 24:
        masks = {}
        for j, c in enumerate(b):
            masks[c] = masks.get(c, 0) | (1 << j)
    else:
        r = b[::-1]
        zero = dict.fromkeys(map(ord, chars), 48)
        masks = {c: int(r.translate(zero | {ord(c): 49}), 2) for c in chars}
    v = (1 << m) - 1
    for mk in map(masks.get, a, repeat(0)):
        u = v & mk
        v = (v + u) | (v ^ u)
    return m - (v & ((1 << m) - 1)).bit_count()
