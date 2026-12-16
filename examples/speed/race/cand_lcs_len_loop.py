from itertools import repeat
from funcs import lcs_len as _inc


def lcs_len(a, b):
    # incumbent bit-parallel loop plus the symmetry swap (step over the shorter string); masks built by the plain loop
    if type(a) is not str or type(b) is not str:
        return _inc(a, b)
    if len(a) > len(b):
        a, b = b, a
    m = len(b)
    if not a:
        return 0
    masks = {}
    for j, c in enumerate(b):
        masks[c] = masks.get(c, 0) | (1 << j)
    full = (1 << m) - 1
    v = full
    ml = list(map(masks.get, a, repeat(0)))
    for i in range(0, len(ml), 128):  # re-mask now and then so the vector does not grow past m + 128 bits
        for mk in ml[i:i + 128]:
            u = v & mk
            v = (v + u) | (v ^ u)
        v &= full
    return m - v.bit_count()
